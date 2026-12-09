import asyncio
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
import trafilatura
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.url_normalizer import validate_public_url

_last_request: dict[str, float] = {}
_robots: dict[str, RobotFileParser] = {}


async def _wait_for_domain(url: str) -> None:
    settings = get_settings()
    host = urlsplit(url).hostname or ""
    wait = settings.min_seconds_between_requests_per_domain - (time.monotonic() - _last_request.get(host, 0))
    if wait > 0:
        await asyncio.sleep(wait)
    _last_request[host] = time.monotonic()


async def _allowed(client: httpx.AsyncClient, url: str) -> bool:
    settings = get_settings()
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if origin not in _robots:
        parser = RobotFileParser()
        parser.set_url(origin + "/robots.txt")
        try:
            response = await client.get(origin + "/robots.txt")
            parser.parse(response.text.splitlines() if response.status_code == 200 else [])
        except httpx.HTTPError:
            parser.parse([])
        _robots[origin] = parser
    return _robots[origin].can_fetch(settings.user_agent, url)


async def fetch_article(url: str) -> tuple[str, str, str]:
    settings = get_settings()
    url = validate_public_url(url, settings.allow_private_source_hosts)
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, headers={"User-Agent": settings.user_agent}, follow_redirects=True) as client:
        if not await _allowed(client, url):
            raise PermissionError("robots.txt disallows article fetching")
        await _wait_for_domain(url)
        response = await client.get(url)
        response.raise_for_status()
        validate_public_url(str(response.url), settings.allow_private_source_hosts)
        if len(response.content) > settings.max_article_bytes:
            raise ValueError("Article exceeds response size limit")
        if "html" not in response.headers.get("content-type", ""):
            raise ValueError("Unsupported article content type")
        soup = BeautifulSoup(response.text, "html.parser")
        canonical = soup.find("link", rel="canonical")
        canonical_url = urljoin(str(response.url), canonical.get("href")) if canonical and canonical.get("href") else str(response.url)
        description = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
        excerpt = description.get("content", "") if description else ""
        extracted = trafilatura.extract(response.text, include_comments=False, include_tables=False) or ""
        return canonical_url, excerpt, extracted[: settings.max_content_characters]


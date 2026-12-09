from urllib.parse import urljoin

import feedparser
import httpx
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.url_normalizer import validate_public_url


def medium_feed_url(url: str) -> str:
    if "/feed/" in url or url.rstrip("/").endswith("/feed"):
        return url
    if "medium.com/@" in url:
        return url.replace("medium.com/@", "medium.com/feed/@")
    if "medium.com/tag/" in url:
        return url.replace("medium.com/tag/", "medium.com/feed/tag/")
    if "medium.com/" in url:
        return url.replace("medium.com/", "medium.com/feed/", 1)
    return url.rstrip("/") + "/feed"


def discover_feed(homepage_url: str) -> list[str]:
    settings = get_settings()
    url = validate_public_url(homepage_url, settings.allow_private_source_hosts)
    candidates: list[str] = []
    with httpx.Client(timeout=settings.request_timeout_seconds, headers={"User-Agent": settings.user_agent}, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        if len(response.content) > settings.max_article_bytes:
            raise ValueError("Homepage exceeds response size limit")
        soup = BeautifulSoup(response.text, "html.parser")
        for link in soup.find_all("link", rel=lambda value: value and "alternate" in value):
            if link.get("type") in {"application/rss+xml", "application/atom+xml"} and link.get("href"):
                candidates.append(urljoin(url, link["href"]))
    candidates.extend(urljoin(url, path) for path in ("/feed", "/rss", "/rss.xml", "/feed.xml", "/atom.xml"))
    return list(dict.fromkeys(candidates))


def preview_feed(feed_url: str, limit: int = 5) -> list[dict[str, str]]:
    settings = get_settings()
    url = validate_public_url(feed_url, settings.allow_private_source_hosts)
    response = httpx.get(url, timeout=settings.request_timeout_seconds, headers={"User-Agent": settings.user_agent}, follow_redirects=True)
    response.raise_for_status()
    if len(response.content) > settings.max_article_bytes:
        raise ValueError("Feed exceeds response size limit")
    parsed = feedparser.parse(response.content)
    if parsed.bozo and not parsed.entries:
        raise ValueError(f"Invalid feed: {parsed.bozo_exception}")
    return [{"title": item.get("title", ""), "url": item.get("link", ""), "summary": item.get("summary", "")} for item in parsed.entries[:limit] if item.get("title") and item.get("link")]


"""One-off backfill of older news for chosen sources.

Google News query sources are re-queried one calendar month at a time
(``after:``/``before:`` instead of ``when:Nd``) so each month gets a few items.
Plain feeds are read in full, and WordPress-style feeds are paged back with
``?paged=N`` until items are older than the start date.

    python -m app.services.backfill --since 2026-01-01 --scope edu
"""
import argparse
import asyncio
import json
import logging
import re
from datetime import UTC, date, datetime

import httpx
from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Source
from app.services.ingestion_pipeline import ingest_source

logger = logging.getLogger(__name__)
WHEN = re.compile(r"when:\d+[dhmy]")
RATE_LIMIT_WAIT = 60


def month_windows(since: date, until: date) -> list[tuple[date, date]]:
    windows, start = [], since.replace(day=1)
    while start <= until:
        end = start.replace(year=start.year + 1, month=1) if start.month == 12 else start.replace(month=start.month + 1)
        windows.append((max(start, since), end))
        start = end
    return windows


def google_news_month_url(feed_url: str, start: date, end: date) -> str:
    window = f"after:{start.isoformat()}+before:{end.isoformat()}"
    return WHEN.sub(window, feed_url) if WHEN.search(feed_url) else feed_url.replace("&hl=", f"+{window}&hl=", 1)


def paged_url(feed_url: str, page: int) -> str:
    return f"{feed_url}{'&' if '?' in feed_url else '?'}paged={page}"


async def backfill_source(source_id: int, since: datetime, per_month: int, max_pages: int, pause: float) -> dict:
    totals = {"fetches": 0, "created": 0, "visible": 0, "errors": 0}

    async def fetch(url: str, limit: int | None, retries: int = 2) -> dict | None:
        with SessionLocal() as db:
            source = db.get(Source, source_id)
            try:
                counts = await ingest_source(db, source, feed_url=url, limit=limit, since=since)
                db.commit()
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and retries:
                    logger.info("Rate limited; waiting %ss before retrying %s", RATE_LIMIT_WAIT, url)
                    await asyncio.sleep(RATE_LIMIT_WAIT)
                    return await fetch(url, limit, retries - 1)
                logger.info("Backfill fetch failed for %s: %s", url, exc)
                totals["errors"] += 1
                return None
            except Exception as exc:  # one bad page must not stop the backfill
                logger.info("Backfill fetch failed for %s: %s", url, exc)
                totals["errors"] += 1
                return None
        totals["fetches"] += 1
        totals["created"] += counts["created"]
        totals["visible"] += counts["visible"]
        await asyncio.sleep(pause)
        return counts

    with SessionLocal() as db:
        source = db.get(Source, source_id)
        feed_url, adapter = source.feed_url, source.adapter_key
    if adapter == "google_news" or "news.google.com" in (feed_url or ""):
        for start, end in month_windows(since.date(), datetime.now(UTC).date()):
            await fetch(google_news_month_url(feed_url, start, end), per_month)
        return totals
    first = await fetch(feed_url, 200)
    if not first or not first.get("oldest") or first["oldest"] < since:
        return totals
    for page in range(2, max_pages + 1):  # page back through WordPress-style feeds
        counts = await fetch(paged_url(feed_url, page), 200)
        if not counts or not counts["entries"] or counts["seen"] == counts["duplicates"]:
            break  # no paging support (same page again) or nothing left
        if counts.get("oldest") and counts["oldest"] < since:
            break
    return totals


async def run_backfill(since: datetime, scope: str | None, names: list[str], per_month: int, max_pages: int,
                       pause: float) -> dict[str, dict]:
    with SessionLocal() as db:
        query = select(Source).where(Source.enabled.is_(True), Source.feed_url.is_not(None))
        if names:
            query = query.where(Source.name.in_(names))
        elif scope:
            query = query.where(Source.scope == scope)
        sources = [(s.id, s.name) for s in db.scalars(query.order_by(Source.id))]
    report = {}
    for source_id, name in sources:
        report[name] = await backfill_source(source_id, since, per_month, max_pages, pause)
        logger.info("Backfilled %s: %s", name, report[name])
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--since", default="2026-01-01", help="earliest publication date (YYYY-MM-DD)")
    parser.add_argument("--scope", default="edu", help="only sources with this scope (ignored with --source)")
    parser.add_argument("--source", action="append", default=[], help="source name; repeatable")
    parser.add_argument("--per-month", type=int, default=5, help="items per month for Google News sources")
    parser.add_argument("--max-pages", type=int, default=5, help="feed pages to walk back for paged feeds")
    parser.add_argument("--pause", type=float, default=2.0, help="seconds between requests")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    init_db()
    since = datetime.fromisoformat(args.since).replace(tzinfo=UTC)
    report = asyncio.run(run_backfill(since, args.scope, args.source, args.per_month, args.max_pages, args.pause))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

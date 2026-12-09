import asyncio
import calendar
import json
import logging
import threading
from datetime import UTC, datetime, timedelta

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models import Article, IngestionRun, Source, utcnow
from app.services.article_fetcher import _wait_for_domain, fetch_article
from app.services.classifier import classify
from app.services.deduplicator import content_hash, find_duplicate, normalize_title
from app.services.local_summarizer import generate_local_summary_async
from app.services.summarizer import clean_text, summarize
from app.services.url_normalizer import normalize_url, url_hash, validate_public_url

logger = logging.getLogger(__name__)
_run_lock = threading.Lock()
_background_tasks: set[asyncio.Task] = set()


def start_background_ingestion(**kwargs) -> bool:
    """Start ingestion without making the caller (a page request) wait for it."""
    if _run_lock.locked():
        return False
    task = asyncio.create_task(run_ingestion(**kwargs))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return True


def close_stale_runs() -> int:
    """Mark runs left 'running' by a previous process (killed mid-run) as interrupted."""
    with SessionLocal() as db:
        stale = db.scalars(select(IngestionRun).where(IngestionRun.status == "running")).all()
        for run in stale:
            run.status, run.finished_at = "interrupted", utcnow()
        db.commit()
        return len(stale)


def ingestion_is_due() -> bool:
    """Return whether at least one enabled source is ready to be crawled."""
    now = utcnow()
    with SessionLocal() as db:
        for source in db.scalars(select(Source).where(Source.enabled.is_(True))):
            if source.last_crawled_at is None:
                return True
            last_crawl = source.last_crawled_at
            if last_crawl.tzinfo is None:
                last_crawl = last_crawl.replace(tzinfo=UTC)
            if last_crawl + timedelta(minutes=source.crawl_interval_minutes) <= now:
                return True
    return False


def _entry_datetime(entry: dict) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(parsed), UTC) if parsed else None


async def ingest_source(
    db: Session, source: Source, *, feed_url: str | None = None, limit: int | None = None,
    since: datetime | None = None,
) -> dict[str, int]:
    """Ingest one source's feed. ``feed_url`` overrides the stored feed for a one-off
    backfill fetch (older page / date-sliced query); such fetches never touch the
    source's cache validators or crawl timestamps."""
    settings = get_settings()
    counts = {"seen": 0, "created": 0, "visible": 0, "rejected": 0, "duplicates": 0}
    one_off = feed_url is not None
    if not (feed_url or source.feed_url):
        raise ValueError("Source has no validated feed URL")
    feed_url = validate_public_url(feed_url or source.feed_url, settings.allow_private_source_hosts)
    headers = {"User-Agent": settings.user_agent}
    if source.etag and not one_off:
        headers["If-None-Match"] = source.etag
    if source.last_modified and not one_off:
        headers["If-Modified-Since"] = source.last_modified
    await _wait_for_domain(feed_url)  # e.g. many Google News queries in a row get 429s
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, follow_redirects=True) as client:
        response = await client.get(feed_url, headers=headers)
    if response.status_code == 304:
        if not one_off:
            source.last_crawled_at = utcnow()
        return counts
    response.raise_for_status()
    if len(response.content) > settings.max_article_bytes:
        raise ValueError("Feed exceeds response size limit")
    parsed = feedparser.parse(response.content)
    if parsed.bozo and not parsed.entries:
        raise ValueError(f"Invalid feed: {parsed.bozo_exception}")
    full_body_budget = settings.max_full_body_articles_per_source_per_run
    deferred = False
    counts["entries"] = len(parsed.entries)
    counts["oldest"] = None
    for entry in parsed.entries[: limit or settings.max_articles_per_source_per_run]:
        title, original = clean_text(entry.get("title", "")), entry.get("link", "")
        if not title or not original:
            continue
        publication = _entry_datetime(entry)
        if publication and (counts["oldest"] is None or publication < counts["oldest"]):
            counts["oldest"] = publication
        if since and publication and publication < since:
            continue
        counts["seen"] += 1
        try:
            canonical = normalize_url(original)
        except ValueError:
            continue
        allowed_patterns = json.loads(source.allowed_url_patterns_json or "[]")
        blocked_patterns = json.loads(source.blocked_url_patterns_json or "[]")
        if allowed_patterns and not any(pattern in canonical for pattern in allowed_patterns):
            continue
        if any(pattern in canonical for pattern in blocked_patterns):
            continue
        digest = url_hash(canonical)
        if db.scalar(select(Article.id).where(Article.url_hash == digest)):
            counts["duplicates"] += 1
            continue
        if source.fetch_article_body and full_body_budget <= 0:
            # Full-body fetch + local summarisation is slow; leave the rest of the
            # backlog for the next run so other sources are not starved.
            deferred = True
            continue
        feed_summary = clean_text(entry.get("summary", ""))
        excerpt, body = feed_summary, ""
        fetched_at = None
        if source.fetch_article_body:
            full_body_budget -= 1
            try:
                fetched_canonical, fetched_excerpt, body = await fetch_article(canonical)
                canonical = normalize_url(fetched_canonical)
                digest = url_hash(canonical)
                excerpt = fetched_excerpt or feed_summary
                fetched_at = utcnow()
            except (httpx.HTTPError, ValueError, PermissionError) as exc:
                logger.info("Article fetch skipped for %s: %s", canonical, exc)
        body_digest = content_hash(body)
        duplicate = find_duplicate(db, digest, body_digest, title)
        result = classify(title, feed_summary, body, source.scope, source.trust_score, publication)
        if duplicate:
            result.status, result.audience, result.rejection_reason = "rejected", "none", "Duplicate article"
            result.signals = []
            counts["duplicates"] += 1
        summary = (await generate_local_summary_async(title, body)) or summarize(title, body, feed_summary)
        article = Article(
            source_id=source.id, original_url=original, canonical_url=canonical, url_hash=digest,
            title=title, normalized_title=normalize_title(title), author=entry.get("author"),
            published_at=publication, fetched_at=fetched_at, excerpt=excerpt,
            summary=summary, content_text=body or None,
            content_hash=body_digest, audience=result.audience, primary_category=result.primary_category,
            secondary_categories_json=json.dumps(result.secondary_categories),
            matched_positive_terms_json=json.dumps(result.positive_terms),
            matched_negative_terms_json=json.dumps(result.negative_terms),
            relevance_score=result.relevance_score, build_score=result.build_score,
            learn_score=result.learn_score, edu_score=result.edu_score, tech_score=result.tech_score,
            signals_json=json.dumps(result.signals), source_trust_score=source.trust_score,
            freshness_score=result.freshness_score, actionability_score=result.actionability_score,
            rejection_reason=result.rejection_reason, status=result.status,
            why_bbt_cares=result.why_bbt_cares, suggested_action=result.suggested_action,
        )
        db.add(article)
        counts["created"] += 1
        counts["visible" if result.status == "visible" else "rejected"] += 1
    if one_off:
        return counts
    # Only remember the feed's cache validators once the whole feed was handled;
    # otherwise a 304 next run would hide the deferred backlog.
    source.etag = None if deferred else response.headers.get("etag")
    source.last_modified = None if deferred else response.headers.get("last-modified")
    source.last_crawled_at = source.last_success_at = utcnow()
    source.failure_count, source.last_error = 0, None
    return counts


async def run_ingestion(source_id: int | None = None, due_only: bool = False) -> dict[str, int]:
    if not _run_lock.acquire(blocking=False):
        return {"errors": 1, "message": "Ingestion already running"}
    totals = {"sources": 0, "seen": 0, "created": 0, "visible": 0, "rejected": 0, "duplicates": 0, "errors": 0}
    try:
        with SessionLocal() as db:
            run = IngestionRun()
            db.add(run)
            db.commit()
            query = select(Source).where(Source.enabled.is_(True))
            if source_id:
                query = query.where(Source.id == source_id)
            # Cheap feed-only sources first, never-crawled before stale, so slow
            # full-body sources cannot hold up everything else.
            sources = sorted(
                db.scalars(query).all(),
                key=lambda s: (bool(s.fetch_article_body), s.last_crawled_at is not None, s.id),
            )
            for source in sources:
                if due_only and source.last_crawled_at:
                    last_crawl = source.last_crawled_at
                    if last_crawl.tzinfo is None:
                        last_crawl = last_crawl.replace(tzinfo=UTC)
                    if last_crawl + timedelta(minutes=source.crawl_interval_minutes) > utcnow():
                        continue
                totals["sources"] += 1
                try:
                    result = await ingest_source(db, source)
                    for key in ("seen", "created", "visible", "rejected", "duplicates"):
                        totals[key] += result[key]
                except Exception as exc:  # source isolation boundary
                    logger.exception("Source %s failed", source.name)
                    source.failure_count += 1
                    source.last_error = str(exc)[:1000]
                    source.last_crawled_at = utcnow()
                    totals["errors"] += 1
                db.commit()
            run.finished_at = utcnow()
            run.status = "completed_with_errors" if totals["errors"] else "completed"
            run.sources_processed, run.items_seen = totals["sources"], totals["seen"]
            run.articles_created, run.articles_visible = totals["created"], totals["visible"]
            run.articles_rejected, run.duplicates, run.errors = totals["rejected"], totals["duplicates"], totals["errors"]
            db.commit()
    finally:
        _run_lock.release()
    return totals


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    init_db()
    print(json.dumps(asyncio.run(run_ingestion()), indent=2))


if __name__ == "__main__":
    main()

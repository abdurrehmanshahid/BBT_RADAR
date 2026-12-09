"""Lightweight, idempotent schema upgrades for existing local databases.

SQLAlchemy's create_all() creates missing tables but never adds columns to an
existing one, so new Article columns are added here and backfilled once.
"""
import json
import logging

from sqlalchemy import Engine, inspect, select, text

logger = logging.getLogger(__name__)

NEW_ARTICLE_COLUMNS = {
    "edu_score": "INTEGER NOT NULL DEFAULT 0",
    "tech_score": "INTEGER NOT NULL DEFAULT 0",
    "signals_json": "TEXT NOT NULL DEFAULT '[]'",
}
PROMOTABLE_REASONS = {None, "Insufficient BBT relevance"}


def migrate(engine: Engine) -> None:
    existing = {column["name"] for column in inspect(engine).get_columns("articles")}
    missing = {name: ddl for name, ddl in NEW_ARTICLE_COLUMNS.items() if name not in existing}
    if not missing:
        return
    with engine.begin() as connection:
        for name, ddl in missing.items():
            connection.execute(text(f"ALTER TABLE articles ADD COLUMN {name} {ddl}"))
    logger.info("Added article columns: %s", ", ".join(missing))
    backfill_signals()


def signals_for_audience(audience: str) -> list[str]:
    return {"both": ["build", "learn"], "build": ["build"], "learn": ["learn"]}.get(audience, [])


def backfill_signals() -> int:
    """Score existing articles for Edu and Tech without undoing manual review decisions."""
    from app.database import SessionLocal
    from app.models import Article
    from app.services.classifier import classify

    promoted = 0
    with SessionLocal() as db:
        for article in db.scalars(select(Article)):
            result = classify(
                article.title, article.excerpt or "", article.content_text or "",
                article.source.scope, article.source_trust_score, article.published_at,
            )
            article.edu_score, article.tech_score = result.edu_score, result.tech_score
            new_signals = [s for s in ("edu", "tech") if s in result.signals]
            if article.status == "rejected" and article.rejection_reason not in PROMOTABLE_REASONS:
                new_signals = []  # duplicates and noise stay rejected
            article.signals_json = json.dumps(signals_for_audience(article.audience) + new_signals)
            if not new_signals:
                continue
            article.relevance_score = max(article.relevance_score, result.edu_score, result.tech_score)
            if article.status in {"archive", "rejected"}:
                article.status, article.rejection_reason = "visible", None
                promoted += 1
            if article.audience == "none":
                article.why_bbt_cares, article.suggested_action = result.why_bbt_cares, result.suggested_action
                article.primary_category = result.primary_category
                article.secondary_categories_json = json.dumps(result.secondary_categories)
                article.matched_positive_terms_json = json.dumps(result.positive_terms)
        db.commit()
    logger.info("Backfilled Edu/Tech signals; %d archived or rejected article(s) now visible", promoted)
    return promoted

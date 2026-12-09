import asyncio
import logging
from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from app.config import get_settings
from app.database import SessionLocal
from app.models import Article, utcnow
from app.services.ingestion_pipeline import run_ingestion

logger = logging.getLogger(__name__)


def cleanup_raw_content() -> None:
    cutoff = utcnow() - timedelta(days=get_settings().raw_content_retention_days)
    with SessionLocal() as db:
        for article in db.scalars(select(Article).where(Article.fetched_at < cutoff, Article.is_saved.is_(False))):
            article.content_text = None
        db.commit()


def start_scheduler() -> BackgroundScheduler | None:
    settings = get_settings()
    if not settings.scheduler_enabled:
        logger.info("Scheduler disabled")
        return None
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(lambda: asyncio.run(run_ingestion(due_only=True)), "interval", minutes=settings.scheduler_interval_minutes, id="ingestion", max_instances=1, coalesce=True)
    scheduler.add_job(cleanup_raw_content, "cron", hour=2, id="cleanup", max_instances=1)
    scheduler.start()
    return scheduler

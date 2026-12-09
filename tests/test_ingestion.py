import asyncio

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Article, IngestionRun, Source
from app.services import ingestion_pipeline as pipeline

FEED = """<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
{items}
</channel></rss>"""
ITEM = "<item><title>Will AI take entry-level jobs? Report {n}</title><link>https://example.com/{src}/{n}</link><description>Graduates and the future of work.</description></item>"


class FakeResponse:
    status_code = 200
    headers = {"etag": "abc"}

    def __init__(self, content: bytes):
        self.content = content

    def raise_for_status(self):
        pass


def _install_fakes(monkeypatch, crawl_order):
    async def fake_get(self, url, headers=None):
        src = url.rstrip("/").rsplit("/", 1)[-1]
        crawl_order.append(src)
        items = "".join(ITEM.format(n=n, src=src) for n in range(10))
        return FakeResponse(FEED.format(items=items).encode())

    async def fake_fetch_article(url):
        return url, "excerpt", "body text " + url

    monkeypatch.setattr("httpx.AsyncClient.get", fake_get)
    monkeypatch.setattr(pipeline, "fetch_article", fake_fetch_article)
    monkeypatch.setattr(pipeline, "validate_public_url", lambda url, allow: url)


def _source(name, full_body, scope="edu", crawled=None):
    return Source(name=name, homepage_url=f"https://example.com/{name}", feed_url=f"https://example.com/feeds/{name}",
                  scope=scope, fetch_article_body=full_body, last_crawled_at=crawled, enabled=True)


def test_feed_only_sources_run_first_and_full_body_work_is_capped(monkeypatch):
    order: list[str] = []
    _install_fakes(monkeypatch, order)
    monkeypatch.setattr(pipeline.get_settings(), "max_full_body_articles_per_source_per_run", 3)
    with SessionLocal() as db:
        db.add_all([_source("slowbody", True), _source("cheapfeed", False)])
        db.commit()
    asyncio.run(pipeline.run_ingestion())
    assert order == ["cheapfeed", "slowbody"]
    with SessionLocal() as db:
        counts = dict(db.execute(select(Source.name, func.count(Article.id)).join(Article).group_by(Source.name)).all())
        slow = db.scalar(select(Source).where(Source.name == "slowbody"))
        assert counts == {"cheapfeed": 10, "slowbody": 3}
        assert slow.etag is None  # backlog deferred, so the feed must be re-read next run


def test_close_stale_runs_marks_interrupted():
    with SessionLocal() as db:
        db.add(IngestionRun())
        db.commit()
    assert pipeline.close_stale_runs() == 1
    with SessionLocal() as db:
        assert db.scalar(select(IngestionRun.status)) == "interrupted"

from datetime import datetime, timedelta

from app.database import SessionLocal
from app.dependencies import csrf_token
from app.models import Article, Source
from app.services.deduplicator import normalize_title
from app.services.ingestion_pipeline import ingestion_is_due
from app.services.url_normalizer import url_hash


def test_core_routes(client):
    assert client.get("/health").status_code == 200
    assert "Morning Brief" in client.get("/").text
    assert client.get("/admin/sources").status_code == 200
    assert client.get("/setup/browser").status_code == 200
    assert "Filter &amp; sort" in client.get("/").text
    assert '/static/img/bb_logo_dark.png' in client.get("/").text
    assert client.get("/static/img/bb_logo_dark.png").status_code == 200


def test_newly_seeded_sources_are_due(client):
    with SessionLocal() as db:
        source = db.query(Source).filter(Source.enabled.is_(True)).first()
        source.last_crawled_at = None
        db.commit()
    assert ingestion_is_due() is True


def test_filter_sort_controls_on_article_pages(client):
    for path in ("/search", "/build", "/learn", "/high-priority", "/saved", "/rejected"):
        response = client.get(path)
        assert response.status_code == 200
        assert 'data-filter-toggle' in response.text
        assert 'id="article-filters"' in response.text
        assert 'name="sort"' in response.text


def test_mark_reviewed(client):
    response = client.post("/morning-brief/mark-reviewed", data={"csrf_token": csrf_token()}, follow_redirects=False)
    assert response.status_code == 303


def test_morning_brief_after_review_with_old_article(client):
    with SessionLocal() as db:
        source = db.query(Source).first()
        url = "https://example.com/evergreen-signal"
        db.add(Article(source_id=source.id, original_url=url, canonical_url=url, url_hash=url_hash(url), title="Evergreen automation guide", normalized_title=normalize_title("Evergreen automation guide"), status="visible", audience="learn", relevance_score=70, published_at=datetime.now() - timedelta(days=5), summary="A useful evergreen guide.", why_bbt_cares="Useful background."))
        db.commit()
    client.post("/morning-brief/mark-reviewed", data={"csrf_token": csrf_token()})
    response = client.get("/")
    assert response.status_code == 200
    assert "Filter &amp; sort" in response.text


def test_invalid_source_url(client):
    response = client.post("/admin/sources", data={"csrf_token": csrf_token(), "name": "Unsafe", "homepage_url": "file:///tmp/a", "feed_url": "", "scope": "both", "trust_score": "5"})
    assert response.status_code in {400, 422, 500}


def test_article_pagination_options(client):
    with SessionLocal() as db:
        source = db.query(Source).first()
        for index in range(12):
            url = f"https://example.com/signal-{index}"
            db.add(Article(source_id=source.id, original_url=url, canonical_url=url, url_hash=url_hash(url), title=f"Automation signal {index}", normalized_title=normalize_title(f"Automation signal {index}"), status="visible", audience="build", relevance_score=70, summary="A useful automation implementation signal.", why_bbt_cares="Useful for a BBT proof of concept."))
        db.commit()
    first = client.get("/build?per_page=5")
    assert first.status_code == 200
    assert first.text.count('class="card card-') == 5
    assert "Page <strong>1</strong> of 3" in first.text
    assert "per_page=5" in first.text
    all_results = client.get("/build?per_page=all")
    assert all_results.text.count('class="card card-') == 12

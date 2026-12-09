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
    for path in ("/search", "/build", "/learn", "/edu", "/tech", "/blog-ideas", "/high-priority", "/saved", "/rejected"):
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


def test_edu_and_tech_pages_and_brief(client):
    with SessionLocal() as db:
        source = db.query(Source).first()
        for signal, title in (("edu", "Will AI take entry-level jobs?"), ("tech", "OpenAI launches a new agent")):
            url = f"https://example.com/{signal}"
            db.add(Article(source_id=source.id, original_url=url, canonical_url=url, url_hash=url_hash(url), title=title, normalized_title=normalize_title(title), status="visible", audience="none", signals_json=f'["{signal}"]', relevance_score=70, summary="Signal.", why_bbt_cares="Blog inspiration."))
        db.commit()
    edu, tech = client.get("/edu"), client.get("/tech")
    assert "Will AI take entry-level jobs?" in edu.text and "OpenAI launches" not in edu.text
    assert "OpenAI launches a new agent" in tech.text and 'class="badge tech"' in tech.text
    brief = client.get("/")
    assert "BBT EDU" in brief.text and "BBT TECH" in brief.text and "Will AI take entry-level jobs?" in brief.text


def test_blog_idea_feedback_saves_article(client):
    with SessionLocal() as db:
        source = db.query(Source).first()
        url = "https://example.com/blog-idea"
        article = Article(source_id=source.id, original_url=url, canonical_url=url, url_hash=url_hash(url), title="AI and graduate jobs", normalized_title=normalize_title("AI and graduate jobs"), status="visible", audience="none", signals_json='["edu"]', relevance_score=70)
        db.add(article); db.commit(); article_id = article.id
    client.post(f"/articles/{article_id}/feedback", data={"csrf_token": csrf_token(), "feedback_type": "potential_blog"})
    assert "AI and graduate jobs" in client.get("/blog-ideas").text

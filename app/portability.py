import argparse
import json
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Article, Source


def export_sources(path: Path) -> None:
    with SessionLocal() as db:
        rows = db.scalars(select(Source)).all()
        data = [{"name": s.name, "homepage_url": s.homepage_url, "feed_url": s.feed_url, "adapter_key": s.adapter_key, "scope": s.scope, "trust_score": s.trust_score, "enabled": s.enabled, "fetch_article_body": s.fetch_article_body} for s in rows]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def import_sources(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    with SessionLocal() as db:
        for row in data:
            existing = db.scalar(select(Source).where(Source.name == row["name"]))
            if existing: continue
            db.add(Source(**row))
        db.commit()


def export_saved(path: Path) -> None:
    with SessionLocal() as db:
        rows = db.scalars(select(Article).where(Article.is_saved.is_(True))).all()
        data = [{"title": a.title, "url": a.canonical_url, "summary": a.summary, "audience": a.audience, "category": a.primary_category, "saved_at": a.updated_at.isoformat()} for a in rows]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["export-sources", "import-sources", "export-saved"]); parser.add_argument("path", type=Path); args = parser.parse_args(); init_db()
    {"export-sources": export_sources, "import-sources": import_sources, "export-saved": export_saved}[args.command](args.path)


if __name__ == "__main__": main()

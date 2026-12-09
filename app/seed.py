import json
from pathlib import Path

from sqlalchemy import select

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models import Source, UserSetting

DEFAULT_SETTINGS = {
    "morning_brief_item_limit": "50",
    "preferred_default_view": "morning",
    "show_evergreen_when_quiet": "true",
}


def seed() -> tuple[int, int]:
    settings = get_settings()
    init_db()
    catalogue = json.loads((Path(__file__).parent / "seed_sources.json").read_text(encoding="utf-8"))
    created_sources = created_settings = 0
    with SessionLocal() as db:
        for item in catalogue:
            existing = db.scalar(select(Source).where(Source.name == item["name"]))
            if existing:
                if (
                    item["adapter_key"] == "hackerrank"
                    and not existing.feed_url
                ):
                    existing.feed_url = item["candidate_feed_urls"][0]
                    existing.enabled = True
                    existing.trust_score = item["trust_score"]
                    existing.disabled_reason = None
                continue
            candidate = item.get("candidate_feed_urls", [])
            db.add(Source(
                name=item["name"], homepage_url=item["homepage_url"],
                feed_url=candidate[0] if candidate else None, adapter_key=item["adapter_key"],
                scope=item["scope"], default_category=item.get("default_category"),
                trust_score=item["trust_score"], enabled=item["enabled_by_default"],
                fetch_article_body=item["fetch_article_body"],
                crawl_interval_minutes=settings.default_crawl_interval_minutes,
                allowed_url_patterns_json=json.dumps(item.get("allowed_url_patterns", [])),
                blocked_url_patterns_json=json.dumps(item.get("blocked_url_patterns", [])),
                include_terms_json=json.dumps(item.get("include_terms", [])),
                exclude_terms_json=json.dumps(item.get("exclude_terms", [])),
                disabled_reason=None if item["enabled_by_default"] else item.get("notes", "Pending validation"),
            ))
            created_sources += 1
        for key, value in DEFAULT_SETTINGS.items():
            existing_setting = db.scalar(select(UserSetting).where(UserSetting.key == key))
            if not existing_setting:
                db.add(UserSetting(key=key, value=value))
                created_settings += 1
            elif key == "morning_brief_item_limit" and existing_setting.value == "5":
                existing_setting.value = "50"
        db.commit()
    return created_sources, created_settings


if __name__ == "__main__":
    sources, settings = seed()
    print(f"Seed complete: {sources} source(s), {settings} setting(s) created.")

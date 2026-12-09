import hashlib
import re

from rapidfuzz.fuzz import ratio
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Article


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", title.lower())).strip()


def content_hash(content: str) -> str | None:
    cleaned = re.sub(r"\s+", " ", content).strip()
    return hashlib.sha256(cleaned.encode()).hexdigest() if cleaned else None


def find_duplicate(db: Session, url_digest: str, body_digest: str | None, title: str) -> Article | None:
    clauses = [Article.url_hash == url_digest]
    if body_digest:
        clauses.append(Article.content_hash == body_digest)
    exact = db.scalar(select(Article).where(or_(*clauses)))
    if exact:
        return exact
    normalized = normalize_title(title)
    recent = db.scalars(select(Article).order_by(Article.id.desc()).limit(250)).all()
    return next((item for item in recent if ratio(normalized, item.normalized_title) >= 94), None)


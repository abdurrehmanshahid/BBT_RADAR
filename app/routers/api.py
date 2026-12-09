from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Article, Source

router = APIRouter(prefix="/api")


@router.get("/articles")
def articles(db: Session = Depends(get_db)):
    rows = db.scalars(select(Article).where(Article.status == "visible", Article.is_hidden.is_(False)).order_by(Article.relevance_score.desc()).limit(100)).all()
    return [{"id": a.id, "title": a.title, "url": a.canonical_url, "summary": a.summary, "audience": a.audience, "category": a.primary_category, "score": a.relevance_score} for a in rows]


@router.get("/sources")
def sources(db: Session = Depends(get_db)):
    return [{"id": s.id, "name": s.name, "enabled": s.enabled, "scope": s.scope, "last_error": s.last_error} for s in db.scalars(select(Source)).all()]


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    return {"visible": db.scalar(select(func.count()).select_from(Article).where(Article.status == "visible")) or 0, "sources": db.scalar(select(func.count()).select_from(Source)) or 0, "source_errors": db.scalar(select(func.count()).select_from(Source).where(Source.last_error.is_not(None))) or 0}


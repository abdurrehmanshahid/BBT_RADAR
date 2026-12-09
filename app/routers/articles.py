import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import require_csrf
from app.models import Article, Feedback
from app.routers.dashboard import templates

router = APIRouter(prefix="/articles")
ALLOWED_FEEDBACK = {"useful", "not_useful", "too_basic", "too_promotional", "wrong_category", "already_known", "potential_product", "potential_course", "potential_blog", "hide", "block_source"}


def _article(db: Session, article_id: int) -> Article:
    item = db.scalar(select(Article).options(selectinload(Article.source)).where(Article.id == article_id))
    if not item:
        raise HTTPException(404, "Article not found")
    return item


@router.get("/{article_id}", response_class=HTMLResponse)
def detail(request: Request, article_id: int, db: Session = Depends(get_db)):
    return templates.TemplateResponse(request, "article_detail.html", {"article": _article(db, article_id)})


@router.post("/{article_id}/save", dependencies=[Depends(require_csrf)])
def save(article_id: int, db: Session = Depends(get_db)):
    item = _article(db, article_id); item.is_saved = not item.is_saved; db.commit()
    return RedirectResponse(f"/articles/{article_id}", 303)


@router.post("/{article_id}/hide", dependencies=[Depends(require_csrf)])
def hide(article_id: int, db: Session = Depends(get_db)):
    item = _article(db, article_id); item.is_hidden = True; db.add(Feedback(article_id=article_id, feedback_type="hide")); db.commit()
    return RedirectResponse("/", 303)


@router.post("/{article_id}/feedback", dependencies=[Depends(require_csrf)])
def feedback(article_id: int, feedback_type: str = Form(...), note: str = Form(""), db: Session = Depends(get_db)):
    item = _article(db, article_id)
    if feedback_type not in ALLOWED_FEEDBACK: raise HTTPException(422, "Unsupported feedback type")
    db.add(Feedback(article_id=article_id, feedback_type=feedback_type, note=note[:1000] or None))
    if feedback_type in {"potential_product", "potential_course", "potential_blog", "useful"}: item.is_saved = True
    if feedback_type == "not_useful": item.relevance_score = max(0, item.relevance_score - 5)
    if feedback_type == "block_source": item.source.enabled = False; item.source.disabled_reason = "Blocked from article feedback"
    db.commit(); return RedirectResponse(f"/articles/{article_id}", 303)


@router.post("/{article_id}/restore", dependencies=[Depends(require_csrf)])
def restore(article_id: int, audience: str = Form("both"), category: str = Form("open-source-tools"), db: Session = Depends(get_db)):
    signals = {"build": ["build"], "learn": ["learn"], "both": ["build", "learn"], "edu": ["edu"], "tech": ["tech"]}
    if audience not in signals: raise HTTPException(422, "Invalid audience")
    item = _article(db, article_id); item.status = "visible"; item.audience = audience if audience in {"build", "learn", "both"} else "none"
    item.signals_json = json.dumps(signals[audience]); item.primary_category = category[:80]; item.rejection_reason = None; db.commit()
    return RedirectResponse(f"/articles/{article_id}", 303)

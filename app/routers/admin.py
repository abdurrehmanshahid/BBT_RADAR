from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import require_csrf
from app.models import Source
from app.routers.dashboard import templates
from app.services.feed_discovery import discover_feed, preview_feed
from app.services.ingestion_pipeline import start_background_ingestion
from app.services.url_normalizer import validate_public_url

router = APIRouter(prefix="/admin")


@router.get("/sources", response_class=HTMLResponse)
def sources(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(request, "admin_sources.html", {"sources": db.scalars(select(Source).order_by(Source.name)).all()})


@router.get("/sources/new", response_class=HTMLResponse)
def source_new(request: Request):
    return templates.TemplateResponse(request, "admin_source_form.html", {"source": None})


@router.get("/sources/{source_id}/edit", response_class=HTMLResponse)
def source_edit(request: Request, source_id: int, db: Session = Depends(get_db)):
    item = db.get(Source, source_id)
    if not item: raise HTTPException(404)
    return templates.TemplateResponse(request, "admin_source_form.html", {"source": item})


def _save_source(db: Session, item: Source, name: str, homepage_url: str, feed_url: str, scope: str, trust_score: int, fetch_article_body: bool, enabled: bool) -> None:
    settings = get_settings()
    item.name = name[:200]
    try:
        item.homepage_url = validate_public_url(homepage_url, settings.allow_private_source_hosts)
        item.feed_url = validate_public_url(feed_url, settings.allow_private_source_hosts) if feed_url else None
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if scope not in {"build", "learn", "both", "edu", "tech"}: raise HTTPException(422, "Invalid scope")
    item.scope, item.trust_score = scope, max(0, min(10, trust_score))
    item.fetch_article_body, item.enabled = fetch_article_body, enabled
    db.add(item); db.commit()


@router.post("/sources", dependencies=[Depends(require_csrf)])
def source_create(name: str = Form(...), homepage_url: str = Form(...), feed_url: str = Form(""), scope: str = Form("both"), trust_score: int = Form(5), fetch_article_body: bool = Form(False), enabled: bool = Form(False), db: Session = Depends(get_db)):
    if not feed_url:
        try:
            candidates = discover_feed(homepage_url)
        except (ValueError, OSError) as exc:
            raise HTTPException(422, str(exc)) from exc
        for candidate in candidates:
            try:
                if preview_feed(candidate): feed_url = candidate; break
            except Exception: continue
    item = Source(name=name, homepage_url=homepage_url)
    _save_source(db, item, name, homepage_url, feed_url, scope, trust_score, fetch_article_body, enabled)
    return RedirectResponse("/admin/sources", 303)


@router.post("/sources/{source_id}", dependencies=[Depends(require_csrf)])
def source_update(source_id: int, name: str = Form(...), homepage_url: str = Form(...), feed_url: str = Form(""), scope: str = Form("both"), trust_score: int = Form(5), fetch_article_body: bool = Form(False), enabled: bool = Form(False), db: Session = Depends(get_db)):
    item = db.get(Source, source_id)
    if not item: raise HTTPException(404)
    _save_source(db, item, name, homepage_url, feed_url, scope, trust_score, fetch_article_body, enabled)
    return RedirectResponse("/admin/sources", 303)


@router.post("/sources/{source_id}/toggle", dependencies=[Depends(require_csrf)])
def toggle(source_id: int, db: Session = Depends(get_db)):
    item = db.get(Source, source_id)
    if not item: raise HTTPException(404)
    item.enabled = not item.enabled; item.disabled_reason = None if item.enabled else "Disabled by administrator"; db.commit()
    return RedirectResponse("/admin/sources", 303)


@router.post("/sources/{source_id}/test", dependencies=[Depends(require_csrf)])
def test_source(source_id: int, db: Session = Depends(get_db)):
    item = db.get(Source, source_id)
    if not item or not item.feed_url: raise HTTPException(400, "Source has no feed")
    try:
        items = preview_feed(item.feed_url); item.last_error = None if items else "Feed returned no usable entries"
    except Exception as exc: item.last_error = str(exc)[:1000]
    db.commit(); return RedirectResponse("/admin/sources", 303)


@router.post("/sources/{source_id}/run", dependencies=[Depends(require_csrf)])
async def run_source(source_id: int):
    start_background_ingestion(source_id=source_id); return RedirectResponse("/admin/sources", 303)


@router.post("/run-ingestion", dependencies=[Depends(require_csrf)])
async def run_all():
    start_background_ingestion(); return RedirectResponse("/admin/sources", 303)

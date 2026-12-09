from datetime import UTC, datetime, timedelta
from math import ceil
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.config import ROOT, get_settings
from app.constants import COMMON_HASHTAGS
from app.database import get_db
from app.dependencies import csrf_token, require_csrf
from app.models import Article, Feedback, Source, UserSetting, utcnow
from app.services.summarizer import truncate_words

router = APIRouter()
templates = Jinja2Templates(directory=ROOT / "app" / "templates")
templates.env.globals["csrf_token"] = csrf_token
templates.env.globals["common_hashtags"] = COMMON_HASHTAGS
templates.env.globals["truncate_words"] = truncate_words


def article_hashtags(article: Article) -> list[tuple[str, str]]:
    import json
    import re

    terms = json.loads(article.matched_positive_terms_json or "[]")
    if article.primary_category:
        terms.insert(0, article.primary_category.replace("-", " "))
    unique: list[tuple[str, str]] = []
    for term in terms:
        label = "#" + "".join(word.capitalize() for word in re.findall(r"[a-zA-Z0-9]+", term))
        if label != "#" and term.lower() not in {query for _, query in unique}:
            unique.append((label, term.lower()))
    return unique[:5]


templates.env.globals["article_hashtags"] = article_hashtags


def article_signals(article: Article) -> list[str]:
    import json

    signals = json.loads(article.signals_json or "[]")
    if not signals and article.audience in {"build", "learn", "both"}:
        signals = ["build", "learn"] if article.audience == "both" else [article.audience]
    return signals


templates.env.globals["article_signals"] = article_signals


def _has_signal(signal: str):
    return Article.signals_json.like(f'%"{signal}"%')


def _setting(db: Session, key: str) -> str | None:
    item = db.scalar(select(UserSetting).where(UserSetting.key == key))
    return item.value if item else None


def _is_older_than(article: Article, cutoff: datetime) -> bool:
    if not article.published_at:
        return False
    published_at = article.published_at
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=UTC)
    return published_at < cutoff


def _visible_query():
    return select(Article).options(selectinload(Article.source)).where(Article.is_hidden.is_(False))


def article_list(request: Request, db: Session, audience: str | None = None, status: str = "visible", saved: bool = False, feedback_type: str | None = None, minimum_score: int | None = None, signal: str | None = None):
    query = _visible_query().where(Article.status == status)
    if audience:
        query = query.where(Article.audience.in_([audience, "both"] if audience != "both" else ["both"]))
    if signal:
        query = query.where(_has_signal(signal))
    if saved:
        query = query.where(Article.is_saved.is_(True))
    if feedback_type:
        query = query.join(Feedback).where(Feedback.feedback_type == feedback_type)
    if minimum_score is not None:
        query = query.where(Article.relevance_score >= minimum_score)
    params = request.query_params
    if params.get("q"):
        search_text = params["q"].lstrip("#").replace("-", " ").strip()
        needle = f"%{search_text}%"
        query = query.where(or_(Article.title.ilike(needle), Article.summary.ilike(needle), Article.why_bbt_cares.ilike(needle), Article.primary_category.ilike(needle), Article.matched_positive_terms_json.ilike(needle)))
    if params.get("category"):
        query = query.where(Article.primary_category == params["category"])
    if params.get("source") and params["source"].isdigit():
        query = query.where(Article.source_id == int(params["source"]))
    if params.get("min_score") and params["min_score"].isdigit():
        query = query.where(Article.relevance_score >= int(params["min_score"]))
    sort = params.get("sort", "relevance")
    order = Article.published_at.desc() if sort == "newest" else Article.source_trust_score.desc() if sort == "trust" else Article.relevance_score.desc()
    all_articles = db.scalars(query.order_by(order).limit(500)).unique().all()
    per_page_raw = params.get("per_page", "10")
    per_page = None if per_page_raw == "all" else int(per_page_raw) if per_page_raw in {"5", "10"} else 10
    page = max(1, int(params.get("page", "1"))) if params.get("page", "1").isdigit() else 1
    total = len(all_articles)
    total_pages = 1 if per_page is None else max(1, ceil(total / per_page))
    page = min(page, total_pages)
    articles = all_articles if per_page is None else all_articles[(page - 1) * per_page:page * per_page]

    def page_url(target_page: int | None = None, target_size: str | None = None) -> str:
        values = dict(params)
        values["page"] = str(target_page or 1)
        if target_size:
            values["per_page"] = target_size
        return f"{request.url.path}?{urlencode(values)}"

    sources = db.scalars(select(Source).order_by(Source.name)).all()
    return templates.TemplateResponse(request, "article_list.html", {"articles": articles, "sources": sources, "title": request.scope.get("route").name.replace("_", " ").title(), "page": page, "total_pages": total_pages, "total_results": total, "per_page_raw": per_page_raw, "previous_url": page_url(page - 1) if page > 1 else None, "next_url": page_url(page + 1) if page < total_pages else None, "size_urls": {size: page_url(1, size) for size in ("5", "10", "all")}})


@router.get("/", response_class=HTMLResponse, name="morning_brief")
def morning_brief(request: Request, db: Session = Depends(get_db)):
    last_raw = _setting(db, "last_dashboard_visit_at")
    last_visit = datetime.fromisoformat(last_raw) if last_raw else None
    base = _visible_query().where(Article.status == "visible")
    new_query = base.where(Article.discovered_at > last_visit) if last_visit else base
    new_items = db.scalars(new_query.order_by(Article.relevance_score.desc()).limit(120)).all()
    all_items = db.scalars(base.order_by(Article.relevance_score.desc()).limit(60)).all()
    critical = new_items[:8]
    critical_ids = {a.id for a in critical}
    build = [a for a in new_items if a.id not in critical_ids and a.audience in {"build", "both"}][:20]
    used_ids = critical_ids | {a.id for a in build}
    learn = [a for a in new_items if a.id not in used_ids and a.audience in {"learn", "both"}][:20]
    used_ids |= {a.id for a in learn}
    edu = [a for a in new_items if a.id not in used_ids and "edu" in article_signals(a)][:20]
    used_ids |= {a.id for a in edu}
    tech = [a for a in new_items if a.id not in used_ids and "tech" in article_signals(a)][:20]
    watch = db.scalars(_visible_query().where(Article.status == "archive").order_by(Article.relevance_score.desc()).limit(8)).all()
    evergreen_cutoff = utcnow() - timedelta(days=2)
    evergreen = [] if new_items else [a for a in all_items if a.is_saved or _is_older_than(a, evergreen_cutoff)][:5]
    saved = db.scalars(base.where(Article.is_saved.is_(True)).order_by(Article.updated_at.desc()).limit(3)).all()
    errors = db.scalar(select(func.count()).select_from(Source).where(Source.last_error.is_not(None))) or 0
    return templates.TemplateResponse(request, "morning.html", {"last_visit": last_visit, "today_label": utcnow().strftime("%A · %d %B"), "new_count": len(new_items), "critical": critical, "build": build, "learn": learn, "edu": edu, "tech": tech, "watch": watch, "evergreen": evergreen, "saved": saved, "source_errors": errors, "high_priority": get_settings().high_priority_score})


@router.post("/morning-brief/mark-reviewed", dependencies=[Depends(require_csrf)])
def mark_reviewed(db: Session = Depends(get_db)):
    item = db.scalar(select(UserSetting).where(UserSetting.key == "last_dashboard_visit_at"))
    if not item:
        item = UserSetting(key="last_dashboard_visit_at", value=utcnow().isoformat())
        db.add(item)
    else:
        item.value = utcnow().isoformat()
    db.commit()
    return RedirectResponse("/", status_code=303)


@router.get("/build", response_class=HTMLResponse, name="bbt_build")
def build(request: Request, db: Session = Depends(get_db)): return article_list(request, db, "build")
@router.get("/search", response_class=HTMLResponse, name="search")
def search(request: Request, db: Session = Depends(get_db)): return article_list(request, db)
@router.get("/learn", response_class=HTMLResponse, name="bbt_learn")
def learn(request: Request, db: Session = Depends(get_db)): return article_list(request, db, "learn")
@router.get("/edu", response_class=HTMLResponse, name="bbt_edu")
def edu(request: Request, db: Session = Depends(get_db)): return article_list(request, db, signal="edu")
@router.get("/tech", response_class=HTMLResponse, name="bbt_tech")
def tech(request: Request, db: Session = Depends(get_db)): return article_list(request, db, signal="tech")
@router.get("/saved", response_class=HTMLResponse, name="saved")
def saved(request: Request, db: Session = Depends(get_db)): return article_list(request, db, saved=True)
@router.get("/rejected", response_class=HTMLResponse, name="rejected")
def rejected(request: Request, db: Session = Depends(get_db)): return article_list(request, db, status="rejected")
@router.get("/product-ideas", response_class=HTMLResponse, name="product_ideas")
def product_ideas(request: Request, db: Session = Depends(get_db)): return article_list(request, db, feedback_type="potential_product")
@router.get("/course-ideas", response_class=HTMLResponse, name="course_ideas")
def course_ideas(request: Request, db: Session = Depends(get_db)): return article_list(request, db, feedback_type="potential_course")
@router.get("/blog-ideas", response_class=HTMLResponse, name="blog_ideas")
def blog_ideas(request: Request, db: Session = Depends(get_db)): return article_list(request, db, feedback_type="potential_blog")


@router.get("/high-priority", response_class=HTMLResponse, name="high_priority")
def high_priority(request: Request, db: Session = Depends(get_db)):
    return article_list(request, db, minimum_score=get_settings().high_priority_score)

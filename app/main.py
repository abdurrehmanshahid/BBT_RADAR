import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import ROOT, get_settings
from app.database import init_db
from app.routers import admin, api, articles, dashboard
from app.routers.dashboard import templates
from app.seed import seed
from app.services.ingestion_pipeline import close_stale_runs, ingestion_is_due, run_ingestion
from app.services.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(); seed(); close_stale_runs(); logger.info("BBT Radar started")
    scheduler = start_scheduler()
    if get_settings().scheduler_enabled and get_settings().run_ingestion_on_startup:
        asyncio.create_task(run_ingestion(due_only=True))
    yield
    if scheduler: scheduler.shutdown(wait=False)


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)


@app.middleware("http")
async def refresh_due_sources_on_navigation(request: Request, call_next):
    response = await call_next(request)
    settings = get_settings()
    is_page_navigation = (
        request.method == "GET"
        and not request.url.path.startswith(("/static", "/health", "/api"))
        and "text/html" in request.headers.get("accept", "")
    )
    if (
        settings.scheduler_enabled
        and is_page_navigation
        and response.status_code < 500
        and ingestion_is_due()
    ):
        asyncio.create_task(run_ingestion(due_only=True))
    return response


app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")
app.include_router(dashboard.router); app.include_router(articles.router); app.include_router(admin.router); app.include_router(api.router)


@app.get("/health")
def health(): return {"status": "ok", "service": "bbt-radar"}


@app.get("/setup/browser", response_class=HTMLResponse)
def browser_setup(request: Request): return templates.TemplateResponse(request, "browser_setup.html", {})

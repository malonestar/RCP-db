"""FastAPI app factory."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from rcpdb.api import health, ingest, ingest_image, plans, recipes, search, triggers
from rcpdb.auth import AuthMiddleware
from rcpdb.config import get_settings
from rcpdb.db import apply_migrations, connect
from rcpdb.ui import pages


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"
UI_DIR = Path(__file__).resolve().parent / "ui"
STATIC_DIR = UI_DIR / "static"
TEMPLATES_DIR = UI_DIR / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.images_dir.mkdir(parents=True, exist_ok=True)
    settings.audio_dir.mkdir(parents=True, exist_ok=True)
    conn = connect(settings.db_path)
    apply_migrations(conn, MIGRATIONS_DIR)
    app.state.db = conn
    app.state.settings = settings
    try:
        yield
    finally:
        conn.close()


def create_app() -> FastAPI:
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    app = FastAPI(title="RCPdb", version="0.1.0", lifespan=lifespan)
    app.add_middleware(AuthMiddleware, mode=settings.auth_mode)

    # JSON API
    app.include_router(health.router)
    app.include_router(ingest.router)
    app.include_router(ingest_image.router)
    app.include_router(plans.router)
    app.include_router(recipes.router)
    app.include_router(search.router)
    app.include_router(triggers.router)

    # HTML UI
    app.include_router(pages.router)

    # Static
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    # /data/ serves user-generated content (recipe images, photos, audio)
    app.mount("/data", StaticFiles(directory=settings.data_dir), name="data")

    app.state.templates = Jinja2Templates(directory=TEMPLATES_DIR)
    return app


app = create_app()

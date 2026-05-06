"""FastAPI app factory."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from rcpdb.api import health, ingest, recipes, search, triggers
from rcpdb.auth import AuthMiddleware
from rcpdb.config import get_settings
from rcpdb.db import apply_migrations, connect


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"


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
    app = FastAPI(title="RCPdb", version="0.1.0", lifespan=lifespan)
    app.add_middleware(AuthMiddleware, mode=settings.auth_mode)
    app.include_router(health.router)
    app.include_router(ingest.router)
    app.include_router(recipes.router)
    app.include_router(search.router)
    app.include_router(triggers.router)
    return app


app = create_app()

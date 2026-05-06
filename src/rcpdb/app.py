"""FastAPI app factory."""
from __future__ import annotations

from fastapi import FastAPI

from rcpdb.api import health


def create_app() -> FastAPI:
    app = FastAPI(title="RCPdb", version="0.1.0")
    app.include_router(health.router)
    return app


app = create_app()

"""Liveness endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/healthz")
def healthz(request: Request) -> dict:
    state = request.app.state
    if hasattr(state, "db"):
        try:
            state.db.execute("SELECT 1").fetchone()
        except Exception as e:
            return {"status": "degraded", "reason": f"db: {e}"}
    if hasattr(state, "settings"):
        if not state.settings.images_dir.is_dir():
            return {"status": "degraded", "reason": "images_dir missing"}
    return {"status": "ok", "version": "0.1.0"}

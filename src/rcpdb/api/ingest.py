"""POST /api/ingest — fetch a URL, parse, enrich, store."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, HttpUrl

from rcpdb.ingestion.pipeline import ingest_url

router = APIRouter(prefix="/api")


class IngestPayload(BaseModel):
    url: HttpUrl
    source: str = "web"


@router.post("/ingest")
async def post_ingest(payload: IngestPayload, request: Request) -> dict:
    db = request.app.state.db
    settings = request.app.state.settings
    try:
        result = await ingest_url(
            url=str(payload.url),
            db=db,
            images_dir=settings.images_dir,
            api_key=settings.anthropic_api_key,
            nyt_cookie=settings.nyt_cookie,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"ingestion failed: {e}") from e
    return {
        "id": result.recipe_id,
        "slug": result.slug,
        "title": result.title,
        "ai_summary": result.ai_summary,
        "already_existed": result.already_existed,
        "url": f"/recipe/{result.slug}",
    }

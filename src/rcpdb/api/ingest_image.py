"""POST /api/ingest-image — extract a recipe from an uploaded photo via Sonnet vision."""
from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from rcpdb.ingestion.pipeline import ingest_image

router = APIRouter(prefix="/api")


# Accepted MIME types — lines up with what Anthropic's vision endpoint accepts
# and what Telegram + iPhone Safari typically deliver.
_ACCEPTED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
_MAX_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post("/ingest-image")
async def post_ingest_image(
    request: Request,
    image: UploadFile = File(...),
    caption: str = Form(""),
    source_url: str | None = Form(None),
) -> dict:
    media_type = (image.content_type or "image/jpeg").lower()
    if media_type not in _ACCEPTED_MEDIA_TYPES:
        raise HTTPException(415, f"unsupported image type: {media_type}")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(400, "empty image upload")
    if len(image_bytes) > _MAX_BYTES:
        raise HTTPException(413, f"image > {_MAX_BYTES // (1024 * 1024)} MB")

    # gif → treat as png for vision input (model-side support for animated gif
    # is uneven; we keep the upload but normalize the media_type hint).
    vision_media_type = "image/png" if media_type == "image/gif" else media_type

    db = request.app.state.db
    settings = request.app.state.settings
    try:
        result = await ingest_image(
            image_bytes=image_bytes,
            media_type=vision_media_type,
            db=db,
            images_dir=settings.images_dir,
            api_key=settings.anthropic_api_key,
            caption=caption,
            source_url=source_url or None,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"image ingestion failed: {e}") from e

    return {
        "id": result.recipe_id,
        "slug": result.slug,
        "title": result.title,
        "ai_summary": result.ai_summary,
        "already_existed": result.already_existed,
        "url": f"/recipe/{result.slug}",
    }

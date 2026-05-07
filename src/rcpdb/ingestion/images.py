"""Download or accept an image and produce JPG hero + WebP variants."""
from __future__ import annotations

import io
from pathlib import Path

import httpx
from PIL import Image, ImageOps


WIDTHS = (200, 400, 800)


def _save_resized(img: Image.Image, out_dir: Path, stem: str) -> dict[str, Path]:
    """Write JPG hero + full WebP + 200/400/800 WebP variants. Caller has already
    EXIF-transposed and converted to RGB."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    jpg_path = out_dir / f"{stem}.jpg"
    img.save(jpg_path, format="JPEG", quality=88)
    paths[f"{stem}.jpg"] = jpg_path

    webp_full = out_dir / f"{stem}.webp"
    img.save(webp_full, format="WEBP", quality=85)
    paths[f"{stem}.webp"] = webp_full

    for w in WIDTHS:
        if img.width <= w:
            continue
        ratio = w / img.width
        resized = img.resize((w, int(img.height * ratio)), Image.LANCZOS)
        p = out_dir / f"{stem}_{w}.webp"
        resized.save(p, format="WEBP", quality=82)
        paths[f"{stem}_{w}.webp"] = p

    return paths


async def download_and_resize(url: str, out_dir: Path, stem: str = "hero") -> dict[str, Path]:
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url, headers={"User-Agent": "RCPdb/0.1"})
        resp.raise_for_status()
        data = resp.content

    img = Image.open(io.BytesIO(data)).convert("RGB")
    return _save_resized(img, out_dir, stem)


def save_uploaded_hero(
    image_bytes: bytes,
    media_type: str,
    out_dir: Path,
    stem: str = "hero",
) -> str:
    """Save a user-uploaded image as the hero for a recipe. Returns the
    relative-to-data-dir path string suitable for storage in
    ``recipes.hero_image_path`` (e.g. ``images/<recipe_id>/hero.jpg``).

    Always normalizes to a JPEG hero plus WebP variants, regardless of input
    format — keeps the rendering path uniform.
    """
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img)  # respect iPhone EXIF rotation
    img = img.convert("RGB")
    _save_resized(img, out_dir, stem)
    # Path is rendered as /data/<this> by the FastAPI static mount; the
    # data_dir-relative form is what gets stored on the row.
    rel = Path("images") / out_dir.name / f"{stem}.jpg"
    return str(rel).replace("\\", "/")

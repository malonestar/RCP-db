"""Download an image and produce JPG hero + WebP variants."""
from __future__ import annotations

import io
from pathlib import Path

import httpx
from PIL import Image


WIDTHS = (200, 400, 800)


async def download_and_resize(url: str, out_dir: Path, stem: str = "hero") -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url, headers={"User-Agent": "RCPdb/0.1"})
        resp.raise_for_status()
        data = resp.content

    img = Image.open(io.BytesIO(data)).convert("RGB")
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

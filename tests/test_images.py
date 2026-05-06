import io
from pathlib import Path

import pytest
from PIL import Image

from rcpdb.ingestion.images import download_and_resize


def _png_bytes(w=1200, h=900) -> bytes:
    img = Image.new("RGB", (w, h), color=(180, 60, 60))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_download_creates_jpg_and_webp_variants(tmp_path: Path, httpx_mock):
    httpx_mock.add_response(url="https://example.com/img.png", content=_png_bytes())
    paths = await download_and_resize(
        "https://example.com/img.png", out_dir=tmp_path, stem="hero",
    )
    assert (tmp_path / "hero.jpg").exists()
    assert (tmp_path / "hero.webp").exists()
    assert (tmp_path / "hero_400.webp").exists()
    assert (tmp_path / "hero_800.webp").exists()
    assert "hero.jpg" in paths


@pytest.mark.asyncio
async def test_download_skips_oversize_variants(tmp_path: Path, httpx_mock):
    # Source image only 300px wide; the 400/800 variants should be skipped.
    httpx_mock.add_response(url="https://example.com/img.png", content=_png_bytes(w=300, h=200))
    await download_and_resize(
        "https://example.com/img.png", out_dir=tmp_path, stem="hero",
    )
    assert (tmp_path / "hero.jpg").exists()
    assert (tmp_path / "hero.webp").exists()
    assert (tmp_path / "hero_200.webp").exists()
    assert not (tmp_path / "hero_400.webp").exists()
    assert not (tmp_path / "hero_800.webp").exists()

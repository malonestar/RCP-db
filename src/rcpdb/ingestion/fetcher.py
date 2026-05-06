"""Fetch a recipe page; gzip the raw HTML for storage."""
from __future__ import annotations

import gzip
from dataclasses import dataclass

import httpx


@dataclass(slots=True)
class FetchResult:
    url: str
    text: str
    gz: bytes


async def fetch_html(url: str, timeout: float = 10.0) -> FetchResult:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        resp = await client.get(url, headers={"User-Agent": "RCPdb/0.1 (+homelab)"})
        resp.raise_for_status()
        text = resp.text
    return FetchResult(url=str(resp.url), text=text, gz=gzip.compress(text.encode("utf-8")))

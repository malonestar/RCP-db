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


# Many recipe sites block default User-Agents. Use a realistic browser UA so the
# common allrecipes/seriouseats/etc. paths just work without per-site special cases.
_UA = (
    "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"
)
_HEADERS = {
    "User-Agent": _UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


async def fetch_html(
    url: str,
    timeout: float = 15.0,
    cookie: str | None = None,
) -> FetchResult:
    headers = dict(_HEADERS)
    if cookie:
        headers["Cookie"] = cookie
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        text = resp.text
    return FetchResult(url=str(resp.url), text=text, gz=gzip.compress(text.encode("utf-8")))

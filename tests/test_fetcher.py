import gzip

import pytest

from rcpdb.ingestion.fetcher import FetchResult, fetch_html


@pytest.mark.asyncio
async def test_fetch_returns_html_and_gzipped_blob(httpx_mock):
    httpx_mock.add_response(url="https://example.com/r", text="<html>hi</html>")
    result = await fetch_html("https://example.com/r")
    assert isinstance(result, FetchResult)
    assert result.text == "<html>hi</html>"
    assert gzip.decompress(result.gz).decode() == "<html>hi</html>"
    assert result.url == "https://example.com/r"

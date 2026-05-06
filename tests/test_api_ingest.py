from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from rcpdb.app import create_app
from rcpdb.ingestion.pipeline import IngestResult


def test_post_ingest_calls_pipeline(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    fake_result = IngestResult(
        recipe_id="abc", slug="test-recipe", title="Test",
        ai_summary="Quick. Done.", already_existed=False,
    )
    with TestClient(app) as client:
        with patch("rcpdb.api.ingest.ingest_url", new=AsyncMock(return_value=fake_result)):
            r = client.post("/api/ingest", json={"url": "https://example.com/r", "source": "web"})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == "abc"
    assert body["url"] == "/recipe/test-recipe"
    assert body["ai_summary"] == "Quick. Done."


def test_post_ingest_502_on_failure(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()

    async def boom(*a, **kw):
        raise RuntimeError("nope")

    with TestClient(app) as client:
        with patch("rcpdb.api.ingest.ingest_url", side_effect=boom):
            r = client.post("/api/ingest", json={"url": "https://example.com/r"})
    assert r.status_code == 502
    assert "ingestion failed" in r.json()["detail"]

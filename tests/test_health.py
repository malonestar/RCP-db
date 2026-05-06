from fastapi.testclient import TestClient

from rcpdb.app import create_app


def test_healthz_returns_ok(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/healthz")
        assert response.status_code == 200
        body = response.json()
        # Phase 1: minimal app, no DB yet — accept ok with version present.
        assert body["status"] == "ok"
        assert body["version"] == "0.1.0"

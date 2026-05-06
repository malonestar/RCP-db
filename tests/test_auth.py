from fastapi.testclient import TestClient

from rcpdb.app import create_app


def test_localhost_allowed_default_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "tailnet-or-lan")
    app = create_app()
    with TestClient(app) as client:
        # TestClient hostname defaults to 'testclient' which we treat as localhost
        r = client.get("/healthz")
        assert r.status_code == 200


def test_open_mode_allows_anything(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/healthz")
        assert r.status_code == 200


def test_as_query_sets_user_cookie(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/healthz?as=jessie")
        assert r.cookies.get("rcpdb_user") == "jessie"

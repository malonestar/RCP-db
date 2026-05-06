import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from rcpdb.app import create_app


DEFAULT_TRIGGERS = Path(__file__).resolve().parent.parent / "data" / "triggers.yaml.default"


def _seed(db):
    db.execute("INSERT INTO recipes (id, slug, title) VALUES ('1','x','X')")
    db.execute(
        "INSERT INTO ingredients (id, recipe_id, position, raw_text, name) VALUES ('i','1',0,'cheese','cheese')"
    )


def test_cheese_tax_fires_for_recipe(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    shutil.copy(DEFAULT_TRIGGERS, tmp_path / "triggers.yaml")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.get("/api/triggers", params={"event": "recipe_view", "recipe_id": "x"})
    assert r.status_code == 200
    ids = [e["id"] for e in r.json()["events"]]
    assert "cheese_tax" in ids


def test_pasta_search_fires_for_query(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    shutil.copy(DEFAULT_TRIGGERS, tmp_path / "triggers.yaml")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/triggers", params={"event": "search", "q": "pasta carbonara"})
    assert "pasta_search" in [e["id"] for e in r.json()["events"]]


def test_no_triggers_when_no_match(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    shutil.copy(DEFAULT_TRIGGERS, tmp_path / "triggers.yaml")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/triggers", params={"event": "search", "q": "tofu"})
    assert r.json()["events"] == []

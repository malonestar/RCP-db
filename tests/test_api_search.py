from fastapi.testclient import TestClient

from rcpdb.app import create_app


def _seed(db):
    db.execute(
        "INSERT INTO recipes (id, slug, title, ai_summary) "
        "VALUES ('1', 'spag', 'Spaghetti', 'quick weeknight pasta')"
    )
    db.execute(
        "INSERT INTO recipes_fts "
        "(recipe_id, title, description, ai_summary, ingredients, steps, tags) "
        "VALUES ('1', 'Spaghetti', '', 'quick weeknight pasta',"
        " 'spaghetti garlic olive oil', 'boil pasta', 'italian pasta')"
    )


def test_search_finds_pasta(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.get("/api/search", params={"q": "pasta"})
    assert r.status_code == 200
    assert any(x["slug"] == "spag" for x in r.json()["results"])


def test_search_empty_query_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/search", params={"q": ""})
    assert r.json()["results"] == []

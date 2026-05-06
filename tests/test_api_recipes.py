import io

from fastapi.testclient import TestClient

from rcpdb.app import create_app


def _seed(db, rid="abc", slug="t"):
    db.execute("INSERT INTO recipes (id, slug, title) VALUES (?,?,?)", (rid, slug, "T"))
    db.execute(
        "INSERT INTO ingredients (id, recipe_id, position, raw_text, name) VALUES (?,?,?,?,?)",
        ("i1", rid, 0, "1 cup flour", "flour"),
    )


def test_get_recipe_by_slug(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.get("/api/recipes/t")
    assert r.status_code == 200
    body = r.json()
    assert body["recipe"]["title"] == "T"
    assert body["ingredients"][0]["name"] == "flour"


def test_get_recipe_404(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/recipes/no-such-thing")
    assert r.status_code == 404


def test_patch_recipe_favorite(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.patch("/api/recipes/t", json={"favorite": True})
        assert r.status_code == 200
        fav = app.state.db.execute("SELECT favorite FROM recipes WHERE slug='t'").fetchone()[0]
        assert fav == 1


def test_mark_cooked(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    client = TestClient(app)
    client.cookies.set("rcpdb_user", "jessie")
    with client:
        _seed(app.state.db)
        r = client.post("/api/recipes/t/cooked")
        assert r.status_code == 200
        row = app.state.db.execute(
            "SELECT times_made, last_made_by FROM recipes WHERE slug='t'"
        ).fetchone()
        assert row[0] == 1
        assert row[1] == "jessie"


def test_upload_photo(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        files = {"file": ("photo.jpg", io.BytesIO(b"fakebytes"), "image/jpeg")}
        r = client.post("/api/recipes/t/photos", files=files, data={"caption": "first try"})
    assert r.status_code == 200
    body = r.json()
    assert body["path"].startswith("images/abc/user/")

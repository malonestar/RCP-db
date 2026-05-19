from fastapi.testclient import TestClient

from rcpdb.app import create_app


def _seed(db, n=6):
    db.execute("INSERT OR IGNORE INTO tags (id, name, category) VALUES (?,?,?)",
               ("tc-italian", "italian", "cuisine"))
    db.execute("INSERT OR IGNORE INTO tags (id, name, category) VALUES (?,?,?)",
               ("tco-main", "main", "course"))
    for i in range(n):
        db.execute(
            "INSERT INTO recipes (id, slug, title, times_made) VALUES (?,?,?,?)",
            (f"r{i}", f"slug-{i}", f"Recipe {i}", 0),
        )
        db.execute("INSERT INTO recipe_tags (recipe_id, tag_id) VALUES (?,?)",
                   (f"r{i}", "tc-italian"))
        db.execute("INSERT INTO recipe_tags (recipe_id, tag_id) VALUES (?,?)",
                   (f"r{i}", "tco-main"))
        db.execute(
            "INSERT INTO ingredients (id, recipe_id, position, raw_text, quantity, unit, name, aisle) VALUES (?,?,?,?,?,?,?,?)",
            (f"i{i}", f"r{i}", 0, "1 cup flour", 1.0, "cup", "flour", "pantry"),
        )


def test_generate_draft(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.post("/api/plans/generate", json={"n": 3, "variety": False})
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["picks"]) == 3


def test_lock_plan_creates_shopping_list(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.post("/api/plans", json={"recipe_ids": ["r0", "r1", "r2"], "name": "Test plan"})
        assert r.status_code == 200, r.text
        plan_id = r.json()["id"]
        g = client.get(f"/api/plans/{plan_id}")
    assert g.status_code == 200
    plan = g.json()
    assert plan["plan"]["name"] == "Test plan"
    assert len(plan["recipes"]) == 3
    assert plan["shopping_list"] is not None
    assert "aisles" in plan["shopping_list"]


def test_swap(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        r = client.post("/api/plans/swap", json={
            "current_pick_ids": ["r0", "r1"],
            "index": 1,
            "filters": {"n": 4},
        })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["recipe_id"] not in {"r0", "r1"}


def test_list_plans(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        _seed(app.state.db)
        client.post("/api/plans", json={"recipe_ids": ["r0", "r1"], "name": "P1"})
        client.post("/api/plans", json={"recipe_ids": ["r2", "r3"], "name": "P2"})
        r = client.get("/api/plans")
    assert r.status_code == 200
    body = r.json()
    assert len(body["plans"]) == 2


def test_get_plan_404(tmp_path, monkeypatch):
    monkeypatch.setenv("RCPDB_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("RCPDB_AUTH_MODE", "open")
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/plans/does-not-exist")
    assert r.status_code == 404

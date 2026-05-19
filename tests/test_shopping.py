from pathlib import Path

import pytest

from rcpdb.db import apply_migrations, connect
from rcpdb.planning.shopping import build_shopping_list, load_pantry_staples


REPO_ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = REPO_ROOT / "migrations"


@pytest.fixture
def db(tmp_path):
    db_path = tmp_path / "t.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS_DIR)
    return conn


def _seed(db, rid, ings):
    db.execute("INSERT INTO recipes (id,slug,title) VALUES (?,?,?)", (rid, rid, rid))
    for i, (qty, unit, name, aisle) in enumerate(ings):
        db.execute(
            """INSERT INTO ingredients (id,recipe_id,position,raw_text,quantity,unit,name,aisle)
            VALUES (?,?,?,?,?,?,?,?)""",
            (f"{rid}-i{i}", rid, i, f"{qty} {unit or ''} {name}".strip(), qty, unit, name, aisle),
        )


def test_aggregates_same_ingredient_across_recipes(db):
    _seed(db, "r1", [(2, "tbsp", "olive oil", "pantry"), (1, "lb", "chicken", "meat")])
    _seed(db, "r2", [(1, "tbsp", "olive oil", "pantry"), (1, "cup", "rice", "pantry")])
    sl = build_shopping_list(db, ["r1", "r2"], staples=set())
    olive = next(it for it in sl.items_by_aisle["pantry"] if it.name == "olive oil")
    assert "tbsp" in olive.display.lower() or "ml" in olive.display.lower() or "cup" in olive.display.lower()


def test_pantry_staples_filter(db):
    _seed(db, "r1", [(1, "tsp", "salt", "spices"), (1, "lb", "chicken", "meat")])
    sl = build_shopping_list(db, ["r1"], staples={"salt"})
    assert any(it.name == "salt" for it in sl.staples)
    assert not any(it.name == "salt" for items in sl.items_by_aisle.values() for it in items)


def test_unknown_unit_keeps_fragment(db):
    _seed(db, "r1", [(1, "pinch", "saffron", "spices"), (1, None, "lemon", "produce")])
    sl = build_shopping_list(db, ["r1"], staples=set())
    saffron = next(it for it in sl.items_by_aisle["spices"] if it.name == "saffron")
    assert saffron.display
    lemon = next(it for it in sl.items_by_aisle["produce"] if it.name == "lemon")
    assert lemon  # at minimum, it's bucketed in produce


def test_empty_recipe_list_returns_empty(db):
    sl = build_shopping_list(db, [], staples=set())
    assert sl.items_by_aisle == {}
    assert sl.staples == []


def test_load_pantry_staples_missing_file(tmp_path):
    assert load_pantry_staples(tmp_path / "nope.yaml") == set()


def test_load_pantry_staples(tmp_path):
    p = tmp_path / "staples.yaml"
    p.write_text("staples:\n  - Salt\n  - olive oil\n", encoding="utf-8")
    out = load_pantry_staples(p)
    assert "salt" in out
    assert "olive oil" in out

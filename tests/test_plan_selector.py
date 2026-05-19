import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rcpdb.db import apply_migrations, connect
from rcpdb.planning.selector import SelectionFilters, generate_draft, swap_pick


REPO_ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = REPO_ROOT / "migrations"


@pytest.fixture
def db(tmp_path):
    db_path = tmp_path / "t.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS_DIR)
    return conn


def _add(db, rid, title, *, cuisine=None, course="main", times_made=0,
         last_made_days_ago=None, favorite=False, jessie_favorite=False, allergens=()):
    last_iso = (
        (datetime.now(timezone.utc) - timedelta(days=last_made_days_ago)).isoformat()
        if last_made_days_ago is not None else None
    )
    db.execute(
        """INSERT INTO recipes (id, slug, title, times_made, last_made_at, favorite, jessie_favorite)
        VALUES (?,?,?,?,?,?,?)""",
        (rid, rid, title, times_made, last_iso, int(favorite), int(jessie_favorite)),
    )
    if cuisine:
        db.execute("INSERT OR IGNORE INTO tags (id,name,category) VALUES (?,?,?)",
                   (f"t-c-{cuisine}", cuisine, "cuisine"))
        db.execute("INSERT INTO recipe_tags (recipe_id, tag_id) VALUES (?,?)",
                   (rid, f"t-c-{cuisine}"))
    db.execute("INSERT OR IGNORE INTO tags (id,name,category) VALUES (?,?,?)",
               (f"t-co-{course}", course, "course"))
    db.execute("INSERT INTO recipe_tags (recipe_id, tag_id) VALUES (?,?)",
               (rid, f"t-co-{course}"))
    for a in allergens:
        db.execute("INSERT OR IGNORE INTO tags (id,name,category) VALUES (?,?,?)",
                   (f"t-a-{a}", a, "allergen"))
        db.execute("INSERT INTO recipe_tags (recipe_id, tag_id) VALUES (?,?)",
                   (rid, f"t-a-{a}"))


def test_picks_n_recipes(db):
    for i in range(5):
        _add(db, f"r{i}", f"Recipe {i}", cuisine=("italian" if i % 2 else "thai"))
    draft = generate_draft(db, n=3, filters=SelectionFilters())
    assert len(draft.picks) == 3


def test_filters_by_allergen_exclusion(db):
    _add(db, "r1", "Cheesy", cuisine="italian", allergens=["dairy"])
    _add(db, "r2", "Vegan Bowl", cuisine="thai")
    draft = generate_draft(db, n=2, filters=SelectionFilters(exclude_allergens=["dairy"]))
    titles = {p.title for p in draft.picks}
    assert "Vegan Bowl" in titles
    assert "Cheesy" not in titles


def test_recently_made_is_downweighted(db):
    _add(db, "r-recent", "Recent", cuisine="italian", times_made=5, last_made_days_ago=3)
    _add(db, "r-stale", "Stale", cuisine="thai", times_made=2, last_made_days_ago=90)
    draft = generate_draft(db, n=1, filters=SelectionFilters())
    assert draft.picks[0].title == "Stale"


def test_variety_prevents_same_cuisine_twice(db):
    for i in range(4):
        _add(db, f"i{i}", f"Italian {i}", cuisine="italian")
    _add(db, "t1", "Thai", cuisine="thai")
    draft = generate_draft(db, n=2, filters=SelectionFilters(variety=True))
    cuisines = {p.cuisine for p in draft.picks}
    assert "italian" in cuisines
    assert "thai" in cuisines


def test_reason_string_present(db):
    _add(db, "r1", "Old", cuisine="italian", times_made=2, last_made_days_ago=120)
    draft = generate_draft(db, n=1, filters=SelectionFilters())
    assert draft.picks[0].reason


def test_swap_returns_next_best(db):
    _add(db, "i1", "Italian A", cuisine="italian")
    _add(db, "i2", "Italian B", cuisine="italian")
    _add(db, "t1", "Thai", cuisine="thai")
    draft = generate_draft(db, n=2, filters=SelectionFilters(variety=True))
    new_pick = swap_pick(
        db, current_pick_ids=[p.recipe_id for p in draft.picks],
        index_to_replace=1, prefer_cuisine=None, filters=SelectionFilters(),
    )
    assert new_pick is not None
    assert new_pick.recipe_id not in [p.recipe_id for p in draft.picks]


def test_swap_returns_none_if_no_more_candidates(db):
    _add(db, "r1", "Only one", cuisine="italian")
    draft = generate_draft(db, n=1, filters=SelectionFilters())
    new_pick = swap_pick(
        db, current_pick_ids=[draft.picks[0].recipe_id],
        index_to_replace=0, filters=SelectionFilters(),
    )
    assert new_pick is None

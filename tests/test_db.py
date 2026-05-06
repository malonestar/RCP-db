from pathlib import Path

from rcpdb.db import apply_migrations, connect


MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def test_apply_migrations_creates_all_tables(tmp_path: Path) -> None:
    db_path = tmp_path / "test.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = {row[0] for row in cur.fetchall()}
    expected = {"recipes", "ingredients", "steps", "tags", "recipe_tags", "recipe_photos"}
    assert expected <= tables, f"missing: {expected - tables}"


def test_apply_migrations_sets_user_version(tmp_path: Path) -> None:
    db_path = tmp_path / "test.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    cur = conn.execute("PRAGMA user_version")
    assert cur.fetchone()[0] >= 1


def test_apply_migrations_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "test.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    apply_migrations(conn, MIGRATIONS)
    cur = conn.execute("PRAGMA user_version")
    assert cur.fetchone()[0] >= 1


def test_fts5_table_exists(tmp_path: Path) -> None:
    db_path = tmp_path / "test.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    cur = conn.execute("SELECT name FROM sqlite_master WHERE name='recipes_fts'")
    assert cur.fetchone() is not None


def test_foreign_keys_on(tmp_path: Path) -> None:
    db_path = tmp_path / "test.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

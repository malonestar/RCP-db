"""SQLite connection + migration applier."""
from __future__ import annotations

import sqlite3
from pathlib import Path


def connect(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.row_factory = sqlite3.Row
    return conn


def _current_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def apply_migrations(conn: sqlite3.Connection, migrations_dir: Path) -> None:
    """Apply any migrations whose number is greater than PRAGMA user_version.

    Migration files terminate with `PRAGMA user_version = N;`, so the version
    bump only happens after every preceding statement has succeeded — that's
    our atomicity guarantee. Manual BEGIN/COMMIT around executescript() is not
    safe in CPython's sqlite3 because executescript issues its own COMMIT.
    """
    current = _current_version(conn)
    files = sorted(migrations_dir.glob("[0-9][0-9][0-9]_*.sql"))
    for path in files:
        version = int(path.name.split("_", 1)[0])
        if version <= current:
            continue
        sql = path.read_text(encoding="utf-8")
        conn.executescript(sql)

"""Uvicorn entrypoint for `uv run rcpdb`."""
from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.environ.get("RCPDB_HOST", "0.0.0.0")
    port = int(os.environ.get("RCPDB_PORT", "8000"))
    log_level = os.environ.get("LOG_LEVEL", "info").lower()
    uvicorn.run("rcpdb.app:app", host=host, port=port, log_level=log_level)


if __name__ == "__main__":
    main()

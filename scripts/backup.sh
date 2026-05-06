#!/usr/bin/env bash
set -euo pipefail

DATA_DIR="${RCPDB_DATA_DIR:-/data}"
DEST="${DATA_DIR}/backups/rcpdb-$(date +%Y-%m-%d).sqlite"

mkdir -p "$(dirname "$DEST")"
sqlite3 "${DATA_DIR}/rcpdb.sqlite" ".backup '${DEST}'"
gzip -f "${DEST}"

# Retain 14 days
find "${DATA_DIR}/backups" -name 'rcpdb-*.sqlite.gz' -mtime +14 -delete

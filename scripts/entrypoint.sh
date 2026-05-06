#!/usr/bin/env bash
set -e

mkdir -p /data/images /data/audio /data/backups

# First-boot copy of default config files; do not overwrite if user has edited.
[ -f /data/triggers.yaml ] || cp /app/data-defaults/triggers.yaml.default /data/triggers.yaml
[ -f /data/pantry_staples.yaml ] && true || cp -n /app/data-defaults/pantry_staples.yaml /data/pantry_staples.yaml 2>/dev/null || true

cron
exec uvicorn rcpdb.app:app --host 0.0.0.0 --port 8000

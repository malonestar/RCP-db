# RCPdb

Recipe library for Kyle and Jessie. CRT-themed FastAPI app with URL ingestion, AI enrichment, search, and a Telegram bridge through `@ms_rpi_claude_bot`.

See `docs/superpowers/specs/2026-05-05-rcpdb-design.md` in the parent `claude_stack` repo for the full design.

## Local dev

```bash
uv sync
uv run rcpdb
# → http://127.0.0.1:8000
```

## Production

Deployed on `pi5-claude-bot` at `192.168.0.214` as a native systemd service:

- Code: `/opt/rcpdb/`
- Config: `/etc/rcpdb/.env`
- Data: `/srv/rcpdb/data/`
- Service: `systemctl status rcpdb`
- LAN: `http://192.168.0.214:8000`
- Tailscale: `http://claude-bot.tail7473ed.ts.net:8000`

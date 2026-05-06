"""/api/triggers — return matched easter-egg events for a context."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request

from rcpdb.triggers.loader import TriggerSet, load_triggers
from rcpdb.triggers.matcher import MatchContext, match_triggers

router = APIRouter(prefix="/api")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_DEFAULT_TRIGGERS = _PROJECT_ROOT / "data" / "triggers.yaml.default"


def _load_for(settings) -> TriggerSet | None:
    path = settings.triggers_path
    if path.exists():
        return load_triggers(path)
    if _DEFAULT_TRIGGERS.exists():
        return load_triggers(_DEFAULT_TRIGGERS)
    return None


@router.get("/triggers")
def triggers(
    request: Request,
    event: str = "recipe_view",
    recipe_id: str | None = None,
    q: str | None = None,
) -> dict:
    settings = request.app.state.settings
    db = request.app.state.db
    ts = _load_for(settings)
    if ts is None:
        return {"events": []}

    ctx = MatchContext(event=event, search_term=q)
    if recipe_id:
        row = db.execute(
            "SELECT id, title FROM recipes WHERE id = ? OR slug = ?", (recipe_id, recipe_id),
        ).fetchone()
        if row:
            ctx.title = row["title"]
            ctx.tags = [
                t["name"] for t in db.execute(
                    """SELECT t.name FROM tags t
                       JOIN recipe_tags rt ON rt.tag_id = t.id
                       WHERE rt.recipe_id = ?""", (row["id"],),
                ).fetchall()
            ]
            ctx.ingredient_names = [
                r["name"] for r in db.execute(
                    "SELECT name FROM ingredients WHERE recipe_id = ?", (row["id"],),
                ).fetchall()
            ]
    fired = match_triggers(ts, ctx)
    return {
        "events": [
            {
                "id": t.id,
                "message": t.message,
                "audio": t.audio,
                "image": t.image,
                "cooldown_seconds": t.cooldown_seconds,
            }
            for t in fired
        ],
    }

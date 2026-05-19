"""Meal-plan endpoints: generate (draft), swap, lock (persist), get, list."""
from __future__ import annotations

import json
import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from rcpdb.planning.selector import (
    Pick, SelectionFilters, generate_draft, swap_pick,
)
from rcpdb.planning.shopping import build_shopping_list, load_pantry_staples, serialize

router = APIRouter(prefix="/api/plans")


class GenerateBody(BaseModel):
    n: int = 4
    cuisines: list[str] = []
    courses: list[str] = ["main"]
    max_total_min: int | None = None
    must_include: list[str] = []
    must_avoid: list[str] = []
    exclude_allergens: list[str] = []
    dietary: list[str] = []
    variety: bool = True
    # Score boost for never-made / >60d / penalty for <14d. On by default
    # (matches prior implicit behaviour). Off = ignore recency in scoring.
    deprioritize_recent: bool = True
    # Hard cutoff: exclude recipes cooked within the last N days. 0 = off.
    exclude_recent_days: int = 0


class SwapBody(BaseModel):
    current_pick_ids: list[str]
    index: int
    prefer_cuisine: str | None = None
    filters: GenerateBody


class LockBody(BaseModel):
    name: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    recipe_ids: list[str]
    notes: str | None = None


def _filters_from_body(b: GenerateBody) -> SelectionFilters:
    return SelectionFilters(
        cuisines=b.cuisines, courses=b.courses, max_total_min=b.max_total_min,
        must_include=b.must_include, must_avoid=b.must_avoid,
        exclude_allergens=b.exclude_allergens, dietary=b.dietary, variety=b.variety,
        deprioritize_recent=b.deprioritize_recent,
        exclude_recent_days=b.exclude_recent_days,
    )


def _pick_to_dict(p: Pick) -> dict:
    return {
        "recipe_id": p.recipe_id, "slug": p.slug, "title": p.title,
        "cuisine": p.cuisine, "course": p.course, "reason": p.reason,
    }


@router.post("/generate")
def post_generate(body: GenerateBody, request: Request) -> dict:
    db = request.app.state.db
    draft = generate_draft(db, n=body.n, filters=_filters_from_body(body))
    return {
        "picks": [_pick_to_dict(p) for p in draft.picks],
        "candidates_considered": draft.candidates_considered,
    }


@router.post("/swap")
def post_swap(body: SwapBody, request: Request) -> dict:
    db = request.app.state.db
    pick = swap_pick(
        db, current_pick_ids=body.current_pick_ids, index_to_replace=body.index,
        filters=_filters_from_body(body.filters), prefer_cuisine=body.prefer_cuisine,
    )
    if not pick:
        raise HTTPException(404, "no swap candidate")
    return _pick_to_dict(pick)


@router.post("")
def lock_plan(body: LockBody, request: Request) -> dict:
    db = request.app.state.db
    settings = request.app.state.settings
    plan_id = str(uuid.uuid4())
    name = body.name or f"Plan {date.today().isoformat()}"
    staples = load_pantry_staples(settings.pantry_staples_path)
    sl = build_shopping_list(db, body.recipe_ids, staples=staples)
    sl_json = serialize(sl)

    db.execute("BEGIN")
    try:
        db.execute(
            """INSERT INTO meal_plans (id, name, start_date, end_date, shopping_list_json, notes, locked)
               VALUES (?,?,?,?,?,?,1)""",
            (plan_id, name, body.start_date, body.end_date, sl_json, body.notes),
        )
        for i, rid in enumerate(body.recipe_ids):
            db.execute(
                """INSERT INTO meal_plan_recipes (id, meal_plan_id, recipe_id, position, meal_slot)
                   VALUES (?,?,?,?,?)""",
                (str(uuid.uuid4()), plan_id, rid, i, "dinner"),
            )
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise

    return {
        "id": plan_id, "name": name, "url": f"/plan/{plan_id}",
        "recipe_count": len(body.recipe_ids),
    }


@router.get("")
def list_plans(request: Request, limit: int = 20) -> dict:
    db = request.app.state.db
    rows = db.execute(
        """SELECT id, name, start_date, end_date, created_at,
                  (SELECT COUNT(*) FROM meal_plan_recipes WHERE meal_plan_id = mp.id) AS recipe_count
           FROM meal_plans mp WHERE locked = 1
           ORDER BY created_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    return {"plans": [dict(r) for r in rows]}


@router.get("/{plan_id}")
def get_plan(plan_id: str, request: Request) -> dict:
    db = request.app.state.db
    plan = db.execute("SELECT * FROM meal_plans WHERE id = ?", (plan_id,)).fetchone()
    if not plan:
        raise HTTPException(404, "plan not found")
    recipes = [dict(r) for r in db.execute(
        """SELECT mpr.*, r.title, r.slug, r.ai_summary, r.hero_image_path
           FROM meal_plan_recipes mpr
           JOIN recipes r ON r.id = mpr.recipe_id
           WHERE mpr.meal_plan_id = ?
           ORDER BY mpr.position""",
        (plan_id,),
    ).fetchall()]
    sl = json.loads(plan["shopping_list_json"]) if plan["shopping_list_json"] else None
    return {"plan": dict(plan), "recipes": recipes, "shopping_list": sl}

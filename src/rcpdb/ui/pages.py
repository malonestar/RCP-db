"""HTML page routes."""
from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from slugify import slugify

from rcpdb.api.search import fts_query
from rcpdb.ingestion.ingredients import parse_line

router = APIRouter()


def _user(request: Request) -> str:
    return request.cookies.get("rcpdb_user", "kyle")


def _conn_label(request: Request) -> str:
    host = request.client.host if request.client else ""
    if host.startswith("100."):
        return "tailnet"
    if host.startswith("192.168."):
        return "lan"
    return "local"


def _recipe_count(db) -> int:
    return db.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    db = request.app.state.db
    recent = [dict(r) for r in db.execute(
        """SELECT id, slug, title, ai_summary, hero_image_path FROM recipes
           ORDER BY created_at DESC LIMIT 12"""
    ).fetchall()]
    stale = [dict(r) for r in db.execute(
        """SELECT id, slug, title, ai_summary, hero_image_path FROM recipes
           WHERE last_made_at IS NOT NULL
           ORDER BY last_made_at ASC LIMIT 8"""
    ).fetchall()]
    favs = [dict(r) for r in db.execute(
        """SELECT id, slug, title, ai_summary, hero_image_path FROM recipes
           WHERE favorite = 1 OR jessie_favorite = 1
           ORDER BY title LIMIT 8"""
    ).fetchall()]
    return request.app.state.templates.TemplateResponse(
        request,
        "home.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "recent": recent, "stale": stale, "favs": favs,
        },
    )


@router.get("/recipe/{slug}", response_class=HTMLResponse)
def recipe_view(slug: str, request: Request):
    db = request.app.state.db
    row = db.execute("SELECT * FROM recipes WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return HTMLResponse("not found", status_code=404)
    rid = row["id"]
    ings = [dict(r) for r in db.execute(
        "SELECT * FROM ingredients WHERE recipe_id = ? ORDER BY position", (rid,)
    ).fetchall()]
    steps = [dict(r) for r in db.execute(
        "SELECT * FROM steps WHERE recipe_id = ? ORDER BY position", (rid,)
    ).fetchall()]
    tags = [dict(r) for r in db.execute(
        """SELECT t.name, t.category FROM tags t
           JOIN recipe_tags rt ON rt.tag_id = t.id
           WHERE rt.recipe_id = ?""", (rid,)
    ).fetchall()]
    photos = [dict(r) for r in db.execute(
        "SELECT * FROM recipe_photos WHERE recipe_id = ? ORDER BY uploaded_at DESC", (rid,)
    ).fetchall()]
    return request.app.state.templates.TemplateResponse(
        request,
        "recipe.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "r": dict(row), "ings": ings, "steps": steps,
            "tags": tags, "photos": photos,
        },
    )


@router.get("/browse", response_class=HTMLResponse)
def browse(
    request: Request,
    cuisine: str = "", course: str = "", dietary: str = "",
):
    db = request.app.state.db
    base_sql = """SELECT DISTINCT r.id, r.slug, r.title, r.ai_summary, r.hero_image_path
                  FROM recipes r"""
    joins, wheres, params = [], [], []
    for cat, val in (("cuisine", cuisine), ("course", course), ("dietary", dietary)):
        if val:
            joins.append(
                f"JOIN recipe_tags rt_{cat} ON rt_{cat}.recipe_id = r.id "
                f"JOIN tags t_{cat} ON t_{cat}.id = rt_{cat}.tag_id"
            )
            wheres.append(f"t_{cat}.category = '{cat}' AND lower(t_{cat}.name) = lower(?)")
            params.append(val)
    sql = base_sql
    if joins:
        sql += " " + " ".join(joins)
    if wheres:
        sql += " WHERE " + " AND ".join(wheres)
    sql += " ORDER BY r.title LIMIT 200"
    results = [dict(r) for r in db.execute(sql, params).fetchall()]
    cuisines = [r["name"] for r in db.execute(
        "SELECT DISTINCT name FROM tags WHERE category='cuisine' ORDER BY name"
    ).fetchall()]
    courses = [r["name"] for r in db.execute(
        "SELECT DISTINCT name FROM tags WHERE category='course' ORDER BY name"
    ).fetchall()]
    dietaries = [r["name"] for r in db.execute(
        "SELECT DISTINCT name FROM tags WHERE category='dietary' ORDER BY name"
    ).fetchall()]
    return request.app.state.templates.TemplateResponse(
        request,
        "browse.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "results": results, "cuisines": cuisines, "courses": courses,
            "dietaries": dietaries,
            "filters": {"cuisine": cuisine, "course": course, "dietary": dietary},
        },
    )


@router.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = ""):
    db = request.app.state.db
    rows: list[dict] = []
    if q.strip():
        rows = [dict(r) for r in db.execute(
            """SELECT r.id, r.slug, r.title, r.ai_summary, r.hero_image_path
               FROM recipes_fts f JOIN recipes r ON r.id = f.recipe_id
               WHERE recipes_fts MATCH ? ORDER BY rank LIMIT 50""",
            (fts_query(q),),
        ).fetchall()]
    return request.app.state.templates.TemplateResponse(
        request,
        "search.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "q": q, "results": rows,
        },
    )


@router.get("/recipe/new", response_class=HTMLResponse)
def new_form(request: Request):
    db = request.app.state.db
    return request.app.state.templates.TemplateResponse(
        request,
        "new.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
        },
    )


@router.post("/recipe/new/save")
def save_manual(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    ingredients: str = Form(...),
    steps: str = Form(...),
    servings: int | None = Form(None),
    total_min: int | None = Form(None),
):
    db = request.app.state.db
    rid = str(uuid.uuid4())
    base = slugify(title) or "recipe"
    slug = base
    i = 2
    while db.execute("SELECT 1 FROM recipes WHERE slug = ?", (slug,)).fetchone():
        slug = f"{base}-{i}"
        i += 1
    db.execute(
        """INSERT INTO recipes (id, slug, title, description, servings, total_min)
           VALUES (?,?,?,?,?,?)""",
        (rid, slug, title, description or None, servings, total_min),
    )
    for idx, line in enumerate(l.strip() for l in ingredients.splitlines() if l.strip()):
        p = parse_line(line)
        db.execute(
            """INSERT INTO ingredients (id, recipe_id, position, raw_text,
                                        quantity, unit, name, prep_note)
               VALUES (?,?,?,?,?,?,?,?)""",
            (str(uuid.uuid4()), rid, idx, p.raw_text,
             p.quantity, p.unit, p.name, p.prep_note),
        )
    for idx, para in enumerate(p.strip() for p in steps.split("\n\n") if p.strip()):
        db.execute(
            "INSERT INTO steps (id, recipe_id, position, text) VALUES (?,?,?,?)",
            (str(uuid.uuid4()), rid, idx, para),
        )
    db.execute(
        """INSERT INTO recipes_fts (recipe_id, title, description, ai_summary, ingredients, steps, tags)
           VALUES (?,?,?,?,?,?,?)""",
        (rid, title, description or "", "", ingredients, steps, ""),
    )
    return RedirectResponse(f"/recipe/{slug}", status_code=303)


@router.get("/recipe/{slug}/edit", response_class=HTMLResponse)
def edit_form(slug: str, request: Request):
    db = request.app.state.db
    row = db.execute("SELECT * FROM recipes WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return HTMLResponse("not found", status_code=404)
    return request.app.state.templates.TemplateResponse(
        request,
        "edit.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "r": dict(row),
        },
    )


@router.get("/plan", response_class=HTMLResponse)
def plan_index(request: Request):
    db = request.app.state.db
    plans = [dict(r) for r in db.execute(
        """SELECT id, name, start_date, end_date, created_at,
                  (SELECT COUNT(*) FROM meal_plan_recipes WHERE meal_plan_id = mp.id) AS recipe_count
           FROM meal_plans mp WHERE locked = 1
           ORDER BY created_at DESC LIMIT 20"""
    ).fetchall()]
    cuisines = [r["name"] for r in db.execute(
        "SELECT DISTINCT name FROM tags WHERE category='cuisine' ORDER BY name"
    ).fetchall()]
    return request.app.state.templates.TemplateResponse(
        request,
        "plan_index.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "plans": plans, "cuisines": cuisines,
        },
    )


@router.get("/plan/{plan_id}", response_class=HTMLResponse)
def plan_detail(plan_id: str, request: Request):
    db = request.app.state.db
    plan = db.execute("SELECT * FROM meal_plans WHERE id = ?", (plan_id,)).fetchone()
    if not plan:
        return HTMLResponse("not found", status_code=404)
    recipes = [dict(r) for r in db.execute(
        """SELECT mpr.*, r.title, r.slug, r.ai_summary, r.hero_image_path,
                  (SELECT name FROM tags t JOIN recipe_tags rt ON rt.tag_id=t.id
                   WHERE rt.recipe_id=r.id AND t.category='cuisine' LIMIT 1) AS cuisine
           FROM meal_plan_recipes mpr
           JOIN recipes r ON r.id = mpr.recipe_id
           WHERE mpr.meal_plan_id = ?
           ORDER BY mpr.position""",
        (plan_id,),
    ).fetchall()]
    shopping = json.loads(plan["shopping_list_json"]) if plan["shopping_list_json"] else None
    return request.app.state.templates.TemplateResponse(
        request,
        "plan_detail.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
            "plan": dict(plan), "recipes": recipes, "shopping": shopping,
        },
    )


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    db = request.app.state.db
    return request.app.state.templates.TemplateResponse(
        request,
        "settings.html",
        {
            "request": request, "user": _user(request),
            "conn_label": _conn_label(request),
            "recipe_count": _recipe_count(db),
        },
    )

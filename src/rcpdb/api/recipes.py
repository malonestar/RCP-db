"""/api/recipes — GET, PATCH, DELETE, mark cooked, upload photo."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

router = APIRouter(prefix="/api/recipes")


class RecipePatch(BaseModel):
    title: str | None = None
    description: str | None = None
    notes: str | None = None
    favorite: bool | None = None
    jessie_favorite: bool | None = None
    servings: int | None = None


def _resolve_recipe_id(db, key: str) -> str | None:
    row = db.execute("SELECT id FROM recipes WHERE id = ? OR slug = ?", (key, key)).fetchone()
    return row["id"] if row else None


@router.get("/{recipe_id}")
def get_recipe(recipe_id: str, request: Request) -> dict:
    db = request.app.state.db
    rid = _resolve_recipe_id(db, recipe_id)
    if not rid:
        raise HTTPException(404, "recipe not found")
    row = db.execute("SELECT * FROM recipes WHERE id = ?", (rid,)).fetchone()
    ings = [dict(r) for r in db.execute(
        "SELECT * FROM ingredients WHERE recipe_id = ? ORDER BY position", (rid,)
    ).fetchall()]
    steps = [dict(r) for r in db.execute(
        "SELECT * FROM steps WHERE recipe_id = ? ORDER BY position", (rid,)
    ).fetchall()]
    tag_rows = db.execute(
        """SELECT t.name, t.category FROM tags t
           JOIN recipe_tags rt ON rt.tag_id = t.id
           WHERE rt.recipe_id = ?""", (rid,)
    ).fetchall()
    photos = [dict(r) for r in db.execute(
        "SELECT * FROM recipe_photos WHERE recipe_id = ? ORDER BY uploaded_at DESC", (rid,)
    ).fetchall()]
    recipe_data = {k: row[k] for k in row.keys() if k != "raw_html_gz"}
    return {
        "recipe": recipe_data,
        "ingredients": ings,
        "steps": steps,
        "tags": [{"name": r["name"], "category": r["category"]} for r in tag_rows],
        "photos": photos,
    }


@router.patch("/{recipe_id}")
def patch_recipe(recipe_id: str, body: RecipePatch, request: Request) -> dict:
    db = request.app.state.db
    rid = _resolve_recipe_id(db, recipe_id)
    if not rid:
        raise HTTPException(404, "recipe not found")
    fields = body.model_dump(exclude_none=True)
    if not fields:
        return {"updated": False}
    sets = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [rid]
    db.execute(
        f"UPDATE recipes SET {sets}, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
        f"WHERE id = ?",
        values,
    )
    return {"updated": True, "fields": list(fields)}


@router.delete("/{recipe_id}")
def delete_recipe(recipe_id: str, request: Request) -> dict:
    db = request.app.state.db
    settings = request.app.state.settings
    rid = _resolve_recipe_id(db, recipe_id)
    if not rid:
        raise HTTPException(404, "recipe not found")
    db.execute("DELETE FROM recipes_fts WHERE recipe_id = ?", (rid,))
    db.execute("DELETE FROM recipes WHERE id = ?", (rid,))
    img_dir: Path = settings.images_dir / rid
    if img_dir.exists():
        shutil.rmtree(img_dir)
    return {"deleted": True, "recipe_id": rid}


@router.post("/{recipe_id}/cooked")
def mark_cooked(recipe_id: str, request: Request) -> dict:
    db = request.app.state.db
    rid = _resolve_recipe_id(db, recipe_id)
    if not rid:
        raise HTTPException(404, "recipe not found")
    user = request.cookies.get("rcpdb_user", "kyle")
    db.execute(
        """UPDATE recipes
           SET times_made = times_made + 1,
               last_made_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
               last_made_by = ?
           WHERE id = ?""",
        (user, rid),
    )
    return {"marked": True, "by": user}


@router.post("/{recipe_id}/photos")
async def upload_photo(
    recipe_id: str,
    request: Request,
    file: UploadFile = File(...),
    caption: str = Form(""),
) -> dict:
    db = request.app.state.db
    settings = request.app.state.settings
    rid = _resolve_recipe_id(db, recipe_id)
    if not rid:
        raise HTTPException(404, "recipe not found")
    photo_id = str(uuid.uuid4())
    user_dir: Path = settings.images_dir / rid / "user"
    user_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "").suffix.lower() or ".jpg"
    dest = user_dir / f"{photo_id}{ext}"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    rel = f"images/{rid}/user/{photo_id}{ext}"
    user = request.cookies.get("rcpdb_user", "kyle")
    db.execute(
        """INSERT INTO recipe_photos (id, recipe_id, path, caption, uploaded_by)
           VALUES (?,?,?,?,?)""",
        (photo_id, rid, rel, caption or None, user),
    )
    return {"id": photo_id, "path": rel}

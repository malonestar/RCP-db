"""/api/search via FTS5."""
from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api")


def fts_query(raw: str) -> str:
    """Tokenize user input into a safe FTS5 prefix-match query."""
    if not raw:
        return ""
    cleaned = raw.replace('"', " ").replace("'", " ").replace("(", " ").replace(")", " ")
    tokens = [t for t in cleaned.split() if t]
    if not tokens:
        return ""
    return " OR ".join(f"{t}*" for t in tokens)


@router.get("/search")
def search(request: Request, q: str = "", limit: int = 25) -> dict:
    db = request.app.state.db
    if not q.strip():
        return {"results": [], "query": q}
    fts_q = fts_query(q)
    rows = db.execute(
        """SELECT r.id, r.slug, r.title, r.ai_summary, r.hero_image_path
           FROM recipes_fts f
           JOIN recipes r ON r.id = f.recipe_id
           WHERE recipes_fts MATCH ?
           ORDER BY rank
           LIMIT ?""",
        (fts_q, limit),
    ).fetchall()
    return {
        "query": q,
        "results": [
            {
                "id": r["id"], "slug": r["slug"], "title": r["title"],
                "ai_summary": r["ai_summary"], "hero_image_path": r["hero_image_path"],
            }
            for r in rows
        ],
    }

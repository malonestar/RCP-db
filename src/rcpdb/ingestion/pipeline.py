"""Orchestrates fetch → parse → enrich → write."""
from __future__ import annotations

import json
import re
import sqlite3
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

from slugify import slugify

from rcpdb.ingestion import enrichment, fetcher, images, ingredients, llm_parse, scraper


@dataclass(slots=True)
class IngestResult:
    recipe_id: str
    slug: str
    title: str
    ai_summary: str = ""
    already_existed: bool = False


_TIMER_RE_MIN = re.compile(r"(\d+)\s*(?:minute|minutes|min|mins)\b", re.IGNORECASE)
_TIMER_RE_HR = re.compile(r"(\d+)\s*(?:hour|hours|hr|hrs)\b", re.IGNORECASE)


def _extract_timer(text: str) -> int | None:
    if m := _TIMER_RE_MIN.search(text):
        return int(m.group(1))
    if m := _TIMER_RE_HR.search(text):
        return int(m.group(1)) * 60
    return None


def _unique_slug(db: sqlite3.Connection, title: str) -> str:
    base = slugify(title) or "recipe"
    candidate = base
    i = 2
    while db.execute("SELECT 1 FROM recipes WHERE slug = ?", (candidate,)).fetchone():
        candidate = f"{base}-{i}"
        i += 1
    return candidate


def _upsert_tag(db: sqlite3.Connection, name: str, category: str) -> str:
    name = name.strip()
    if not name:
        return ""
    row = db.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    tag_id = str(uuid.uuid4())
    db.execute("INSERT INTO tags (id, name, category) VALUES (?,?,?)", (tag_id, name, category))
    return tag_id


async def ingest_url(
    url: str,
    db: sqlite3.Connection,
    images_dir: Path,
    api_key: str,
) -> IngestResult:
    # 1. Dedupe
    existing = db.execute(
        "SELECT id, slug, title, ai_summary FROM recipes WHERE source_url = ?", (url,),
    ).fetchone()
    if existing:
        return IngestResult(
            recipe_id=existing["id"], slug=existing["slug"], title=existing["title"],
            ai_summary=existing["ai_summary"] or "", already_existed=True,
        )

    # 2. Fetch
    fetched = await fetcher.fetch_html(url)

    # 3. Parse via recipe-scrapers; fall back to LLM
    parsed = scraper.parse_html(fetched.text, url=fetched.url)
    if not parsed.success or not parsed.ingredient_lines:
        llm = llm_parse.llm_parse(fetched.text, api_key=api_key)
        if not llm.success:
            raise RuntimeError(f"could not parse recipe from {url}")
        parsed = scraper.ParsedRecipe(
            success=True,
            title=llm.title, description=llm.description, author=llm.author,
            image_url=llm.image_url, yields=llm.yields,
            total_min=llm.total_min, prep_min=llm.prep_min, cook_min=llm.cook_min,
            ingredient_lines=llm.ingredient_lines,
            instruction_paragraphs=llm.instruction_paragraphs,
        )

    recipe_id = str(uuid.uuid4())

    # 4. Hero image (best-effort)
    hero_path: str | None = None
    if parsed.image_url:
        try:
            await images.download_and_resize(
                parsed.image_url, out_dir=images_dir / recipe_id, stem="hero",
            )
            hero_path = f"images/{recipe_id}/hero.jpg"
        except Exception:
            hero_path = None

    # 5. Enrichment (best-effort)
    enriched = enrichment.enrich(
        title=parsed.title, ingredients=parsed.ingredient_lines,
        instructions=parsed.instruction_paragraphs, api_key=api_key,
    )

    # 6. Write
    domain = urlparse(url).netloc
    slug = _unique_slug(db, parsed.title)

    try:
        db.execute(
            """INSERT INTO recipes
            (id, slug, title, source_url, source_domain, description, author,
             prep_min, cook_min, total_min, hero_image_path, ai_summary, difficulty,
             raw_html_gz, raw_parsed_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                recipe_id, slug, parsed.title, url, domain, parsed.description,
                parsed.author, parsed.prep_min, parsed.cook_min, parsed.total_min,
                hero_path, enriched.ai_summary or None, enriched.difficulty,
                fetched.gz, json.dumps(asdict(parsed)),
            ),
        )
        # Ingredients
        for i, line in enumerate(parsed.ingredient_lines):
            parsed_line = ingredients.parse_line(line)
            aisle = enriched.ingredient_aisles.get(parsed_line.name)
            db.execute(
                """INSERT INTO ingredients
                (id, recipe_id, position, raw_text, quantity, unit, name, prep_note, aisle)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), recipe_id, i, parsed_line.raw_text,
                 parsed_line.quantity, parsed_line.unit, parsed_line.name,
                 parsed_line.prep_note, aisle),
            )
        # Steps
        for i, step in enumerate(parsed.instruction_paragraphs):
            db.execute(
                """INSERT INTO steps (id, recipe_id, position, text, timer_minutes)
                VALUES (?,?,?,?,?)""",
                (str(uuid.uuid4()), recipe_id, i, step, _extract_timer(step)),
            )
        # Tags
        all_tag_names: list[tuple[str, str]] = []
        for c in enriched.cuisine: all_tag_names.append((c, "cuisine"))
        for d in enriched.dietary: all_tag_names.append((d, "dietary"))
        for a in enriched.allergens: all_tag_names.append((a, "allergen"))
        if enriched.course: all_tag_names.append((enriched.course, "course"))
        for m in enriched.mood: all_tag_names.append((m, "mood"))
        for t in enriched.auto_trigger_tags: all_tag_names.append((t, "custom"))

        for name, category in all_tag_names:
            tag_id = _upsert_tag(db, name, category)
            if tag_id:
                db.execute(
                    "INSERT OR IGNORE INTO recipe_tags (recipe_id, tag_id) VALUES (?, ?)",
                    (recipe_id, tag_id),
                )

        # FTS5
        ing_text = " ".join(
            r["name"] for r in db.execute(
                "SELECT name FROM ingredients WHERE recipe_id = ?", (recipe_id,),
            ).fetchall()
        )
        steps_text = " ".join(parsed.instruction_paragraphs)
        tags_text = " ".join(name for name, _ in all_tag_names)
        db.execute(
            """INSERT INTO recipes_fts (recipe_id, title, description, ai_summary, ingredients, steps, tags)
            VALUES (?,?,?,?,?,?,?)""",
            (recipe_id, parsed.title, parsed.description or "", enriched.ai_summary or "",
             ing_text, steps_text, tags_text),
        )
    except Exception:
        # Best-effort cleanup; the partial INSERT will be discarded by caller's transaction.
        raise

    return IngestResult(
        recipe_id=recipe_id, slug=slug, title=parsed.title,
        ai_summary=enriched.ai_summary or "",
    )

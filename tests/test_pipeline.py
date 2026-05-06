import gzip
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from rcpdb.db import apply_migrations, connect
from rcpdb.ingestion import scraper as scraper_mod
from rcpdb.ingestion.fetcher import FetchResult
from rcpdb.ingestion.pipeline import ingest_url


MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


@pytest.fixture
def db(tmp_path):
    db_path = tmp_path / "t.sqlite"
    conn = connect(db_path)
    apply_migrations(conn, MIGRATIONS)
    return conn


def _fake_parsed():
    return scraper_mod.ParsedRecipe(
        success=True,
        title="Test Pasta",
        description="A test recipe.",
        author="Tester",
        image_url="",  # skip image download
        yields="4 servings",
        total_min=30, prep_min=10, cook_min=20,
        ingredient_lines=["1 lb spaghetti", "2 tbsp olive oil", "3 cloves garlic"],
        instruction_paragraphs=[
            "Boil water and cook pasta for 10 minutes.",
            "Heat oil and sauté garlic for 2 minutes.",
            "Toss together and serve.",
        ],
    )


def _fake_enrichment():
    return MagicMock(
        success=True, cuisine=["Italian"], dietary=[], allergens=[],
        course="main", mood=[], difficulty=2, ai_summary="Quick weeknight pasta. Done in 30.",
        ingredient_aisles={"olive oil": "pantry", "spaghetti": "pantry", "garlic": "produce"},
        auto_trigger_tags=["pasta"],
    )


@pytest.mark.asyncio
async def test_ingest_url_writes_recipe_with_ingredients_steps_tags(db, tmp_path):
    fake_html = "<html>...</html>"

    async def fake_fetch(url, timeout=10.0):
        return FetchResult(url=url, text=fake_html, gz=gzip.compress(fake_html.encode()))

    with patch("rcpdb.ingestion.pipeline.fetcher.fetch_html", side_effect=fake_fetch), \
         patch("rcpdb.ingestion.pipeline.scraper.parse_html", return_value=_fake_parsed()), \
         patch("rcpdb.ingestion.pipeline.enrichment.enrich", return_value=_fake_enrichment()):
        result = await ingest_url(
            "https://example.com/pasta", db=db, images_dir=tmp_path / "imgs", api_key="sk-test",
        )

    assert result.recipe_id
    assert result.slug == "test-pasta"
    assert result.title == "Test Pasta"
    assert "Quick weeknight pasta" in result.ai_summary

    # Recipe row
    r = db.execute("SELECT * FROM recipes WHERE id = ?", (result.recipe_id,)).fetchone()
    assert r["title"] == "Test Pasta"
    assert r["source_domain"] == "example.com"
    assert r["raw_html_gz"] is not None  # raw HTML stored

    # Ingredients
    ings = db.execute("SELECT * FROM ingredients WHERE recipe_id = ? ORDER BY position", (result.recipe_id,)).fetchall()
    assert len(ings) == 3
    assert "spaghetti" in ings[0]["name"].lower()

    # Steps with timer extraction
    steps = db.execute("SELECT * FROM steps WHERE recipe_id = ? ORDER BY position", (result.recipe_id,)).fetchall()
    assert len(steps) == 3
    assert steps[0]["timer_minutes"] == 10
    assert steps[1]["timer_minutes"] == 2
    assert steps[2]["timer_minutes"] is None

    # Tags include cuisine + course + auto_trigger_tags
    tag_rows = db.execute(
        """SELECT t.name, t.category FROM tags t JOIN recipe_tags rt ON rt.tag_id = t.id
           WHERE rt.recipe_id = ?""", (result.recipe_id,),
    ).fetchall()
    tag_names = {r["name"] for r in tag_rows}
    assert "Italian" in tag_names
    assert "main" in tag_names
    assert "pasta" in tag_names

    # FTS5 row
    fts = db.execute("SELECT title FROM recipes_fts WHERE recipe_id = ?", (result.recipe_id,)).fetchone()
    assert fts and fts["title"] == "Test Pasta"


@pytest.mark.asyncio
async def test_ingest_dedupes_on_source_url(db, tmp_path):
    db.execute(
        "INSERT INTO recipes (id, slug, title, source_url, ai_summary) "
        "VALUES ('r1','t','T','https://x.com/r','sum')"
    )
    result = await ingest_url(
        "https://x.com/r", db=db, images_dir=tmp_path, api_key="sk-test",
    )
    assert result.already_existed is True
    assert result.recipe_id == "r1"
    assert result.title == "T"
    assert result.ai_summary == "sum"


@pytest.mark.asyncio
async def test_ingest_falls_back_to_llm_when_scraper_fails(db, tmp_path):
    fake_html = "<html>shrug</html>"

    async def fake_fetch(url, timeout=10.0):
        return FetchResult(url=url, text=fake_html, gz=gzip.compress(fake_html.encode()))

    failed_parsed = scraper_mod.ParsedRecipe(success=False)
    fake_llm = MagicMock(
        success=True, title="LLM Pancakes", description="", author="",
        image_url="", yields="", total_min=20, prep_min=5, cook_min=15,
        ingredient_lines=["1 cup flour", "2 eggs"],
        instruction_paragraphs=["Mix.", "Cook 5 minutes."],
    )

    with patch("rcpdb.ingestion.pipeline.fetcher.fetch_html", side_effect=fake_fetch), \
         patch("rcpdb.ingestion.pipeline.scraper.parse_html", return_value=failed_parsed), \
         patch("rcpdb.ingestion.pipeline.llm_parse.llm_parse", return_value=fake_llm), \
         patch("rcpdb.ingestion.pipeline.enrichment.enrich",
               return_value=MagicMock(
                   success=True, cuisine=[], dietary=[], allergens=[],
                   course="breakfast", mood=[], difficulty=1, ai_summary="",
                   ingredient_aisles={}, auto_trigger_tags=[],
               )):
        result = await ingest_url(
            "https://exotic.example.com/r", db=db, images_dir=tmp_path / "imgs", api_key="sk-test",
        )

    assert result.title == "LLM Pancakes"
    ings = db.execute("SELECT COUNT(*) FROM ingredients WHERE recipe_id = ?", (result.recipe_id,)).fetchone()[0]
    assert ings == 2

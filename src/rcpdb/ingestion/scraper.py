"""Thin wrapper around recipe-scrapers."""
from __future__ import annotations

from dataclasses import dataclass, field

from recipe_scrapers import scrape_html


@dataclass(slots=True)
class ParsedRecipe:
    success: bool
    title: str = ""
    description: str = ""
    author: str = ""
    image_url: str = ""
    image_urls: list[str] = field(default_factory=list)
    yields: str = ""
    total_min: int | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    ingredient_lines: list[str] = field(default_factory=list)
    instruction_paragraphs: list[str] = field(default_factory=list)
    instruction_step_images: list[str] = field(default_factory=list)


def _safe_int(v) -> int | None:
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def parse_html(html: str, url: str) -> ParsedRecipe:
    try:
        scraper = scrape_html(html=html, org_url=url)
    except Exception:
        return ParsedRecipe(success=False)

    def _try(fn, default=""):
        try:
            return fn() or default
        except Exception:
            return default

    try:
        title = scraper.title() or ""
    except Exception:
        return ParsedRecipe(success=False)

    if not title:
        return ParsedRecipe(success=False)

    instructions = _try(scraper.instructions, "")
    paragraphs = [p.strip() for p in instructions.split("\n") if p.strip()] if instructions else []

    return ParsedRecipe(
        success=True,
        title=title,
        description=_try(scraper.description, ""),
        author=_try(scraper.author, ""),
        image_url=_try(scraper.image, ""),
        yields=_try(scraper.yields, ""),
        total_min=_safe_int(_try(scraper.total_time, None)),
        prep_min=_safe_int(_try(scraper.prep_time, None)),
        cook_min=_safe_int(_try(scraper.cook_time, None)),
        ingredient_lines=_try(scraper.ingredients, []) or [],
        instruction_paragraphs=paragraphs,
    )

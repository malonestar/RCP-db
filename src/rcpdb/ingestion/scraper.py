"""Thin wrapper around recipe-scrapers."""
from __future__ import annotations

from dataclasses import dataclass, field

from recipe_scrapers import scrape_html


# Friendly source-name fallback for sites where recipe-scrapers' .site_name()
# returns empty. Keep this list deliberately small — only sites Kyle/Jessie
# actually use. Anything else falls back to the bare domain.
_DOMAIN_TO_NAME: dict[str, str] = {
    "pinchofyum.com": "Pinch of Yum",
    "smittenkitchen.com": "Smitten Kitchen",
    "food52.com": "Food52",
    "simplyrecipes.com": "Simply Recipes",
    "bbcgoodfood.com": "BBC Good Food",
    "allrecipes.com": "Allrecipes",
    "cooking.nytimes.com": "NYT Cooking",
    "seriouseats.com": "Serious Eats",
    "bonappetit.com": "Bon Appétit",
    "food.com": "Food.com",
    "halfbakedharvest.com": "Half Baked Harvest",
    "thekitchn.com": "The Kitchn",
    "epicurious.com": "Epicurious",
    "minimalistbaker.com": "Minimalist Baker",
    "cookingclassy.com": "Cooking Classy",
    "budgetbytes.com": "Budget Bytes",
    "skinnytaste.com": "Skinnytaste",
    "loveandlemons.com": "Love and Lemons",
    "kingarthurbaking.com": "King Arthur Baking",
    "americastestkitchen.com": "America's Test Kitchen",
}


def resolve_source_name(scraper_site_name: str, domain: str) -> str:
    """Pick the best human-readable source label for a recipe.

    Order: scraper.site_name() → fallback dict → bare domain.
    Strips leading "www." from the bare-domain fallback so we never display
    "www.example.com" in the UI.
    """
    if scraper_site_name and scraper_site_name.strip():
        return scraper_site_name.strip()
    domain = (domain or "").removeprefix("www.")
    return _DOMAIN_TO_NAME.get(domain, domain)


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
    site_name: str = ""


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
        site_name=_try(scraper.site_name, ""),
    )

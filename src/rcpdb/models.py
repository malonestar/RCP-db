"""Dataclass models. No ORM — plain Python over sqlite3.Row."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class Recipe:
    id: str
    slug: str
    title: str
    source_url: str | None = None
    source_domain: str | None = None
    description: str | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    total_min: int | None = None
    servings: int | None = None
    author: str | None = None
    hero_image_path: str | None = None
    ai_summary: str | None = None
    difficulty: int | None = None
    notes: str | None = None
    favorite: bool = False
    jessie_favorite: bool = False
    times_made: int = 0
    last_made_at: str | None = None
    last_made_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_row(cls, row: Any) -> "Recipe":
        return cls(
            id=row["id"], slug=row["slug"], title=row["title"],
            source_url=row["source_url"], source_domain=row["source_domain"],
            description=row["description"], prep_min=row["prep_min"],
            cook_min=row["cook_min"], total_min=row["total_min"],
            servings=row["servings"], author=row["author"],
            hero_image_path=row["hero_image_path"], ai_summary=row["ai_summary"],
            difficulty=row["difficulty"], notes=row["notes"],
            favorite=bool(row["favorite"]), jessie_favorite=bool(row["jessie_favorite"]),
            times_made=row["times_made"], last_made_at=row["last_made_at"],
            last_made_by=row["last_made_by"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )


@dataclass(slots=True)
class Ingredient:
    id: str
    recipe_id: str
    position: int
    raw_text: str
    name: str
    quantity: float | None = None
    unit: str | None = None
    prep_note: str | None = None
    section: str | None = None
    aisle: str | None = None


@dataclass(slots=True)
class Step:
    id: str
    recipe_id: str
    position: int
    text: str
    timer_minutes: int | None = None
    image_path: str | None = None


@dataclass(slots=True)
class Tag:
    id: str
    name: str
    category: str  # cuisine|dietary|allergen|course|mood|season|time-bucket|custom


@dataclass(slots=True)
class RecipePhoto:
    id: str
    recipe_id: str
    path: str
    caption: str | None = None
    uploaded_by: str | None = None
    uploaded_at: str | None = None

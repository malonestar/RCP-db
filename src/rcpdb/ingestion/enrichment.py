"""AI enrichment: cuisine/dietary/allergens/course/mood/difficulty/summary/aisles/triggers."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from anthropic import Anthropic


SYSTEM = (
    "You enrich recipe metadata. Output ONLY valid JSON. "
    "Be conservative on allergens — only mark when ingredients clearly contain them. "
    "ai_summary is exactly two sentences, punchy, no marketing fluff."
)

USER_TEMPLATE = """Recipe title: {title}
Ingredients: {ingredients}
Instructions (first 1500 chars): {instructions}

Output JSON:
{{
  "cuisine": ["string"],
  "dietary": ["string"],
  "allergens": ["string"],
  "course": "appetizer|main|side|dessert|breakfast|snack|drink",
  "mood": ["string"],
  "difficulty": 1-5,
  "ai_summary": "two sentences",
  "ingredient_aisles": {{ "ingredient name": "produce|dairy|meat|pantry|frozen|bakery|spices|other" }},
  "auto_trigger_tags": ["string"]
}}
"""


@dataclass(slots=True)
class Enrichment:
    success: bool
    cuisine: list[str] = field(default_factory=list)
    dietary: list[str] = field(default_factory=list)
    allergens: list[str] = field(default_factory=list)
    course: str = ""
    mood: list[str] = field(default_factory=list)
    difficulty: int | None = None
    ai_summary: str = ""
    ingredient_aisles: dict[str, str] = field(default_factory=dict)
    auto_trigger_tags: list[str] = field(default_factory=list)


def enrich(
    title: str,
    ingredients: list[str],
    instructions: list[str],
    api_key: str,
    model: str = "claude-haiku-4-5",
) -> Enrichment:
    if not api_key:
        return Enrichment(success=False)
    client = Anthropic(api_key=api_key)
    instr_text = " ".join(instructions)[:1500]
    prompt = USER_TEMPLATE.format(title=title, ingredients=ingredients, instructions=instr_text)
    try:
        msg = client.messages.create(
            model=model, max_tokens=1500, system=SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        out = "".join(b.text for b in msg.content if hasattr(b, "text"))
        cleaned = out.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").strip()
            cleaned = cleaned.removesuffix("```").strip()
        data = json.loads(cleaned)
    except Exception:
        return Enrichment(success=False)

    return Enrichment(
        success=True,
        cuisine=data.get("cuisine", []) or [],
        dietary=data.get("dietary", []) or [],
        allergens=data.get("allergens", []) or [],
        course=data.get("course", "") or "",
        mood=data.get("mood", []) or [],
        difficulty=data.get("difficulty"),
        ai_summary=data.get("ai_summary", "") or "",
        ingredient_aisles=data.get("ingredient_aisles", {}) or {},
        auto_trigger_tags=data.get("auto_trigger_tags", []) or [],
    )

"""Anthropic-backed fallback parser for sites recipe-scrapers can't handle."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from anthropic import Anthropic


SYSTEM_PROMPT = (
    "You extract structured recipe data from raw web page text. "
    "Output ONLY valid JSON conforming to the schema."
)

USER_TEMPLATE = """Extract the recipe from the page text below. Output JSON with this schema:
{{
  "title": "string",
  "description": "string",
  "author": "string",
  "yields": "string",
  "total_min": number_or_null,
  "prep_min": number_or_null,
  "cook_min": number_or_null,
  "ingredient_lines": ["string", ...],
  "instruction_paragraphs": ["string", ...],
  "image_url": "string"
}}

Page text:
---
{text}
---

If the page is not a recipe, output: {{"title": ""}}.
"""


@dataclass(slots=True)
class LLMParsed:
    success: bool
    title: str = ""
    description: str = ""
    author: str = ""
    image_url: str = ""
    yields: str = ""
    total_min: int | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    ingredient_lines: list[str] = field(default_factory=list)
    instruction_paragraphs: list[str] = field(default_factory=list)


def llm_parse(text: str, api_key: str, model: str = "claude-haiku-4-5") -> LLMParsed:
    if not api_key:
        return LLMParsed(success=False)
    client = Anthropic(api_key=api_key)
    try:
        msg = client.messages.create(
            model=model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": USER_TEMPLATE.format(text=text[:30000])}],
        )
        out_text = "".join(b.text for b in msg.content if hasattr(b, "text"))
        cleaned = out_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").strip()
            cleaned = cleaned.removesuffix("```").strip()
        data = json.loads(cleaned)
    except Exception:
        return LLMParsed(success=False)

    if not data.get("title"):
        return LLMParsed(success=False)

    return LLMParsed(
        success=True,
        title=data.get("title", ""),
        description=data.get("description", "") or "",
        author=data.get("author", "") or "",
        image_url=data.get("image_url", "") or "",
        yields=data.get("yields", "") or "",
        total_min=data.get("total_min"),
        prep_min=data.get("prep_min"),
        cook_min=data.get("cook_min"),
        ingredient_lines=data.get("ingredient_lines", []) or [],
        instruction_paragraphs=data.get("instruction_paragraphs", []) or [],
    )

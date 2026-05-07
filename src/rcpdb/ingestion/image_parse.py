"""Anthropic-vision-backed parser for recipe images.

Accepts a recipe photo (cookbook page, screenshot, handwritten card, magazine
clipping, etc.) and returns the same structured shape as ``llm_parse.py`` plus
a ``site_name`` that the model may infer from visible branding.
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field

from anthropic import Anthropic


SYSTEM_PROMPT = (
    "You extract structured recipe data from images of recipes. "
    "Sources may be cookbook pages, handwritten cards, magazine clippings, "
    "screenshots of websites, or photos of printed recipes. "
    "Output ONLY valid JSON conforming to the schema. Do not invent ingredients "
    "or steps that are not visible in the image."
)

USER_TEMPLATE_PREFIX = """Extract the recipe shown in the image. Output JSON with this schema:
{
  "title": "string",
  "description": "string (optional, e.g. a one-line subtitle if shown)",
  "yields": "string (optional, e.g. 'serves 4', '12 cookies')",
  "total_min": number_or_null,
  "prep_min": number_or_null,
  "cook_min": number_or_null,
  "ingredient_lines": ["string", ...],
  "instruction_paragraphs": ["string", ...],
  "site_name": "string or null (e.g. 'NYT Cooking', 'Pinch of Yum', 'from a cookbook', 'handwritten card')",
  "source_url": "string or null (only if visible in image)",
  "author": "string or null"
}

If the image is not a recipe, output: {"title": ""}.
"""


@dataclass(slots=True)
class ImageParsed:
    success: bool
    title: str = ""
    description: str = ""
    author: str = ""
    yields: str = ""
    total_min: int | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    ingredient_lines: list[str] = field(default_factory=list)
    instruction_paragraphs: list[str] = field(default_factory=list)
    site_name: str = ""
    source_url: str = ""


def parse_image(
    image_bytes: bytes,
    media_type: str,
    api_key: str,
    caption: str = "",
    model: str = "claude-sonnet-4-6",
) -> ImageParsed:
    if not api_key:
        return ImageParsed(success=False)

    client = Anthropic(api_key=api_key)
    user_text = USER_TEMPLATE_PREFIX
    if caption:
        user_text += f"\nUser-provided context (treat as a hint about source/origin): {caption}\n"

    try:
        msg = client.messages.create(
            model=model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": base64.standard_b64encode(image_bytes).decode("ascii"),
                    }},
                    {"type": "text", "text": user_text},
                ],
            }],
        )
        out_text = "".join(b.text for b in msg.content if hasattr(b, "text"))
        cleaned = out_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").strip()
            cleaned = cleaned.removesuffix("```").strip()
        data = json.loads(cleaned)
    except Exception:
        return ImageParsed(success=False)

    if not data.get("title"):
        return ImageParsed(success=False)

    return ImageParsed(
        success=True,
        title=data.get("title", ""),
        description=data.get("description", "") or "",
        author=data.get("author", "") or "",
        yields=data.get("yields", "") or "",
        total_min=data.get("total_min"),
        prep_min=data.get("prep_min"),
        cook_min=data.get("cook_min"),
        ingredient_lines=data.get("ingredient_lines", []) or [],
        instruction_paragraphs=data.get("instruction_paragraphs", []) or [],
        site_name=data.get("site_name", "") or "",
        source_url=data.get("source_url", "") or "",
    )

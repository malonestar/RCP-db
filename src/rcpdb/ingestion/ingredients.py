"""Ingredient line parser via ingredient-parser-nlp."""
from __future__ import annotations

from dataclasses import dataclass

from ingredient_parser import parse_ingredient


@dataclass(slots=True)
class ParsedIngredient:
    raw_text: str
    name: str
    quantity: float | None = None
    unit: str | None = None
    prep_note: str | None = None


def _short_unit(unit_obj) -> str | None:
    """ingredient-parser returns either '' (count) or a pint.Unit. We want a short string."""
    if unit_obj is None or unit_obj == "":
        return None
    try:
        # pint short form: '~' format spec → 'tbsp', 'oz', etc.
        return f"{unit_obj:~}"
    except (TypeError, ValueError):
        s = str(unit_obj).strip()
        return s or None


def parse_line(line: str) -> ParsedIngredient:
    raw = line.strip()
    if not raw:
        return ParsedIngredient(raw_text=raw, name="")
    try:
        result = parse_ingredient(raw)
    except Exception:
        return ParsedIngredient(raw_text=raw, name=raw)

    qty: float | None = None
    unit: str | None = None
    if result.amount:
        amt = result.amount[0]
        try:
            qty = float(amt.quantity) if amt.quantity is not None else None
        except (TypeError, ValueError):
            qty = None
        unit = _short_unit(amt.unit)

    name = ""
    if result.name:
        name = result.name[0].text or ""
    if not name:
        name = raw

    prep_bits: list[str] = []
    if result.preparation and result.preparation.text:
        prep_bits.append(result.preparation.text)
    if result.comment and result.comment.text:
        prep_bits.append(result.comment.text)
    prep = ", ".join(prep_bits) if prep_bits else None

    return ParsedIngredient(
        raw_text=raw, name=name.strip(), quantity=qty, unit=unit, prep_note=prep,
    )

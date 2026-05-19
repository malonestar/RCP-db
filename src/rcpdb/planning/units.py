"""Unit normalization. Math in metric/count, render friendly."""
from __future__ import annotations

from enum import Enum


class UnitFamily(str, Enum):
    VOLUME = "volume"
    WEIGHT = "weight"
    COUNT = "count"
    UNKNOWN = "unknown"


_VOLUME_TO_ML = {
    "ml": 1.0, "milliliter": 1.0, "millilitre": 1.0,
    "l": 1000.0, "liter": 1000.0, "litre": 1000.0,
    "tsp": 4.929, "teaspoon": 4.929, "teaspoons": 4.929,
    "tbsp": 14.787, "tablespoon": 14.787, "tablespoons": 14.787,
    "fl oz": 29.574, "fluid ounce": 29.574, "fluid ounces": 29.574,
    "cup": 236.588, "cups": 236.588, "cp": 236.588,
    "pint": 473.176, "pints": 473.176, "pt": 473.176,
    "quart": 946.353, "quarts": 946.353, "qt": 946.353,
    "gallon": 3785.41, "gallons": 3785.41, "gal": 3785.41,
}

_WEIGHT_TO_G = {
    "g": 1.0, "gram": 1.0, "grams": 1.0,
    "kg": 1000.0, "kilogram": 1000.0, "kilograms": 1000.0,
    "oz": 28.3495, "ounce": 28.3495, "ounces": 28.3495,
    "lb": 453.592, "lbs": 453.592, "pound": 453.592, "pounds": 453.592,
}

_COUNT_UNITS = {"", "whole", "each", "ea", "piece", "pieces"}


def family(unit: str | None) -> UnitFamily:
    u = (unit or "").strip().lower()
    if u in _VOLUME_TO_ML:
        return UnitFamily.VOLUME
    if u in _WEIGHT_TO_G:
        return UnitFamily.WEIGHT
    if u in _COUNT_UNITS:
        return UnitFamily.COUNT
    return UnitFamily.UNKNOWN


def canonical(qty: float, unit: str | None) -> tuple[float, UnitFamily]:
    """Return quantity in canonical unit (ml / g / count) and the family."""
    fam = family(unit)
    u = (unit or "").strip().lower()
    if fam is UnitFamily.VOLUME:
        return qty * _VOLUME_TO_ML[u], fam
    if fam is UnitFamily.WEIGHT:
        return qty * _WEIGHT_TO_G[u], fam
    if fam is UnitFamily.COUNT:
        return qty, fam
    return qty, UnitFamily.UNKNOWN


def friendly(canonical_qty: float, fam: UnitFamily) -> str:
    """Render canonical quantity in a kitchen-friendly unit."""
    if fam is UnitFamily.VOLUME:
        if canonical_qty >= 480:
            return f"{canonical_qty/236.588:.2g} cup"
        if canonical_qty >= 60:
            return f"{canonical_qty/236.588:.2g} cup"
        if canonical_qty >= 14:
            return f"{canonical_qty/14.787:.2g} tbsp"
        return f"{canonical_qty/4.929:.2g} tsp"
    if fam is UnitFamily.WEIGHT:
        if canonical_qty >= 454:
            return f"{canonical_qty/453.592:.2g} lb"
        if canonical_qty >= 28:
            return f"{canonical_qty/28.3495:.2g} oz"
        return f"{canonical_qty:.0f} g"
    if fam is UnitFamily.COUNT:
        return f"{canonical_qty:.2g}"
    return f"{canonical_qty:.2g}"


def sum_quantities(pairs: list[tuple[float, str | None]]) -> dict[str, tuple[float, str]]:
    """Sum (qty, unit) pairs by family. Returns {family_name: (canonical_total, friendly_string)}."""
    totals: dict[UnitFamily, float] = {}
    for qty, unit in pairs:
        if qty is None:
            continue
        canon, fam = canonical(qty, unit)
        if fam is UnitFamily.UNKNOWN:
            continue
        totals[fam] = totals.get(fam, 0.0) + canon
    return {fam.value: (total, friendly(total, fam)) for fam, total in totals.items()}

"""Shopping-list aggregation. Walks the ingredients of every recipe in a plan,
sums quantities by family (volume / weight / count), groups by aisle, splits
out pantry staples."""
from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field

from rcpdb.planning.units import canonical, family, friendly, UnitFamily


_AISLE_ORDER = ["produce", "dairy", "meat", "frozen", "bakery", "spices", "pantry", "other"]


@dataclass(slots=True)
class ShoppingItem:
    name: str
    display: str
    aisle: str
    raw_lines: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ShoppingList:
    items_by_aisle: dict[str, list[ShoppingItem]]
    staples: list[ShoppingItem]

    def to_dict(self) -> dict:
        return {
            "aisles": {
                a: [{"name": it.name, "display": it.display, "raw_lines": it.raw_lines}
                    for it in self.items_by_aisle.get(a, [])]
                for a in _AISLE_ORDER
            },
            "staples": [
                {"name": it.name, "display": it.display, "raw_lines": it.raw_lines}
                for it in self.staples
            ],
        }


def _normalize_name(s: str) -> str:
    return s.strip().lower()


def build_shopping_list(
    db: sqlite3.Connection, recipe_ids: list[str], staples: set[str],
) -> ShoppingList:
    if not recipe_ids:
        return ShoppingList(items_by_aisle={}, staples=[])
    placeholders = ",".join("?" for _ in recipe_ids)
    rows = db.execute(
        f"""SELECT name, quantity, unit, aisle, raw_text
            FROM ingredients
            WHERE recipe_id IN ({placeholders})""",
        recipe_ids,
    ).fetchall()

    grouped: dict[str, dict] = {}
    for r in rows:
        key = _normalize_name(r["name"] or "")
        if not key:
            continue
        bucket = grouped.setdefault(
            key,
            {"name": r["name"], "aisle": r["aisle"] or "other",
             "quantities": [], "raw_lines": [], "fragments": []},
        )
        bucket["raw_lines"].append(r["raw_text"])
        if r["aisle"] and bucket["aisle"] == "other":
            bucket["aisle"] = r["aisle"]
        if r["quantity"] is not None and family(r["unit"]) is not UnitFamily.UNKNOWN:
            bucket["quantities"].append((float(r["quantity"]), r["unit"]))
        else:
            qty_str = ""
            if r["quantity"] is not None:
                qty_str = f"{r['quantity']:g} "
            unit_str = r["unit"] or ""
            text = (qty_str + unit_str).strip()
            if text:
                bucket["fragments"].append(text)

    items_by_aisle: dict[str, list[ShoppingItem]] = defaultdict(list)
    staples_out: list[ShoppingItem] = []

    for key, b in grouped.items():
        display_parts: list[str] = []
        if b["quantities"]:
            sums: dict[UnitFamily, float] = {}
            for qty, unit in b["quantities"]:
                canon, fam = canonical(qty, unit)
                sums[fam] = sums.get(fam, 0.0) + canon
            for fam, total in sums.items():
                display_parts.append(friendly(total, fam))
        for frag in b["fragments"]:
            display_parts.append(frag)
        display = " + ".join(display_parts) if display_parts else ""

        item = ShoppingItem(
            name=b["name"], display=display, aisle=b["aisle"], raw_lines=b["raw_lines"],
        )
        if key in staples:
            staples_out.append(item)
        else:
            items_by_aisle[b["aisle"]].append(item)

    for aisle in items_by_aisle:
        items_by_aisle[aisle].sort(key=lambda it: it.name.lower())
    staples_out.sort(key=lambda it: it.name.lower())

    return ShoppingList(items_by_aisle=dict(items_by_aisle), staples=staples_out)


def serialize(sl: ShoppingList) -> str:
    return json.dumps(sl.to_dict(), ensure_ascii=False)


def load_pantry_staples(path) -> set[str]:
    import yaml
    if not path or not path.exists():
        return set()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {s.lower().strip() for s in (raw.get("staples") or [])}

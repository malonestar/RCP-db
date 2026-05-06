"""YAML trigger loader with mtime-based hot reload."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True, frozen=True)
class Match:
    type: str | None = None  # search_term, tag, ingredient, title
    value: str | None = None
    in_: tuple[str, ...] = ()
    any_of: tuple["Match", ...] = ()

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Match":
        if "any_of" in d:
            return cls(any_of=tuple(cls.from_dict(x) for x in d["any_of"]))
        return cls(
            type=d.get("type"),
            value=d.get("value"),
            in_=tuple(d.get("in", []) or []),
        )


@dataclass(slots=True, frozen=True)
class Trigger:
    id: str
    match: Match
    message: str
    audio: str | None = None
    image: str | None = None
    cooldown_seconds: int = 600
    fires_on: tuple[str, ...] = ("recipe_view",)


@dataclass(slots=True, frozen=True)
class TriggerSet:
    triggers: tuple[Trigger, ...]
    default_cooldown: int = 600


_cache: dict[str, tuple[float, TriggerSet]] = {}


def load_triggers(path: Path) -> TriggerSet:
    """Load triggers, respecting an mtime-based cache for cheap hot reload."""
    key = str(path)
    mtime = path.stat().st_mtime
    cached = _cache.get(key)
    if cached and cached[0] == mtime:
        return cached[1]

    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    default_cd = int((raw.get("defaults") or {}).get("cooldown_seconds", 600))
    triggers = []
    for entry in raw.get("triggers", []) or []:
        triggers.append(
            Trigger(
                id=entry["id"],
                match=Match.from_dict(entry["match"]),
                message=entry["message"],
                audio=entry.get("audio"),
                image=entry.get("image"),
                cooldown_seconds=int(entry.get("cooldown_seconds", default_cd)),
                fires_on=tuple(entry.get("fires_on", ["recipe_view"])),
            )
        )
    ts = TriggerSet(triggers=tuple(triggers), default_cooldown=default_cd)
    _cache[key] = (mtime, ts)
    return ts

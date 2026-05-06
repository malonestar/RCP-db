"""Match triggers against a search-or-recipe-view context."""
from __future__ import annotations

from dataclasses import dataclass, field

from rcpdb.triggers.loader import Match, Trigger, TriggerSet


@dataclass(slots=True)
class MatchContext:
    event: str  # 'search' | 'recipe_view'
    search_term: str | None = None
    tags: list[str] = field(default_factory=list)
    ingredient_names: list[str] = field(default_factory=list)
    title: str | None = None


def _term_in(needle: str, haystack: str | None) -> bool:
    if not haystack:
        return False
    return needle.lower() in haystack.lower()


def _name_list_contains(needle: str, items: list[str]) -> bool:
    return any(needle.lower() in i.lower() for i in items)


def _match_one(m: Match, ctx: MatchContext) -> bool:
    if m.any_of:
        return any(_match_one(child, ctx) for child in m.any_of)
    if m.type == "search_term":
        if m.value:
            return _term_in(m.value, ctx.search_term)
        if m.in_:
            return any(_term_in(v, ctx.search_term) for v in m.in_)
        return False
    if m.type == "tag":
        if m.value:
            return any(t.lower() == m.value.lower() for t in ctx.tags)
        if m.in_:
            wanted = {x.lower() for x in m.in_}
            return any(t.lower() in wanted for t in ctx.tags)
        return False
    if m.type == "ingredient":
        if m.value:
            return _name_list_contains(m.value, ctx.ingredient_names)
        if m.in_:
            return any(_name_list_contains(v, ctx.ingredient_names) for v in m.in_)
        return False
    if m.type == "title":
        return _term_in(m.value or "", ctx.title)
    return False


def match_triggers(ts: TriggerSet, ctx: MatchContext) -> list[Trigger]:
    out: list[Trigger] = []
    for t in ts.triggers:
        if ctx.event not in t.fires_on:
            continue
        if _match_one(t.match, ctx):
            out.append(t)
    return out

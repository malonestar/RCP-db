"""Meal-plan candidate selector with scoring + variety."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(slots=True)
class SelectionFilters:
    cuisines: list[str] = field(default_factory=list)
    courses: list[str] = field(default_factory=list)
    max_total_min: int | None = None
    must_include: list[str] = field(default_factory=list)
    must_avoid: list[str] = field(default_factory=list)
    exclude_allergens: list[str] = field(default_factory=list)
    dietary: list[str] = field(default_factory=list)
    variety: bool = True
    recent_plan_history: int = 4
    # When True (default), score boosts "never made" and "made long ago" and
    # penalises "made within 14d". Turn off for pure ranking by favorites/variety.
    deprioritize_recent: bool = True
    # When > 0, filter out any recipe with last_made_at within this many days.
    # Hard cutoff, not a score nudge.
    exclude_recent_days: int = 0


@dataclass(slots=True)
class Pick:
    recipe_id: str
    title: str
    slug: str
    cuisine: str | None
    course: str | None
    score: int
    reason: str


@dataclass(slots=True)
class Draft:
    picks: list[Pick]
    candidates_considered: int


def _days_since(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (datetime.now(timezone.utc) - dt).days


def _score_recipe(
    row, recent_plan_recipe_ids: set[str], n: int, deprioritize_recent: bool = True,
) -> tuple[int, str]:
    score = 0
    reasons: list[str] = []
    if deprioritize_recent and row["times_made"] == 0:
        score += 10
        reasons.append("new!")
    days = _days_since(row["last_made_at"])
    if deprioritize_recent and days is not None:
        if days > 60:
            score += 5
            reasons.append(f"haven't made in {days}d")
        if days < 14:
            score -= 20
            reasons.append(f"made {days}d ago")
    if row["favorite"]:
        score += 3
        reasons.append("favorite")
    if row["jessie_favorite"] and n >= 3:
        score += 5
        reasons.append("jessie's pick")
    if row["id"] in recent_plan_recipe_ids:
        score -= 10
        reasons.append("in recent plan")
    return score, ", ".join(reasons) or "no reason"


def _candidate_query(db: sqlite3.Connection, filters: SelectionFilters) -> list:
    sql = "SELECT r.* FROM recipes r"
    joins: list[str] = []
    wheres: list[str] = []
    params: list = []

    if filters.cuisines:
        joins.append("JOIN recipe_tags rt_c ON rt_c.recipe_id = r.id JOIN tags t_c ON t_c.id = rt_c.tag_id")
        placeholders = ",".join("?" for _ in filters.cuisines)
        wheres.append(f"t_c.category='cuisine' AND lower(t_c.name) IN ({placeholders})")
        params.extend([c.lower() for c in filters.cuisines])

    if filters.courses:
        joins.append("JOIN recipe_tags rt_co ON rt_co.recipe_id = r.id JOIN tags t_co ON t_co.id = rt_co.tag_id")
        placeholders = ",".join("?" for _ in filters.courses)
        wheres.append(f"t_co.category='course' AND lower(t_co.name) IN ({placeholders})")
        params.extend([c.lower() for c in filters.courses])

    if filters.max_total_min:
        wheres.append("(r.total_min IS NULL OR r.total_min <= ?)")
        params.append(filters.max_total_min)

    if filters.exclude_recent_days and filters.exclude_recent_days > 0:
        wheres.append(
            "(r.last_made_at IS NULL "
            "OR julianday('now') - julianday(r.last_made_at) > ?)"
        )
        params.append(filters.exclude_recent_days)

    if filters.exclude_allergens:
        for a in filters.exclude_allergens:
            wheres.append(
                """r.id NOT IN (
                    SELECT rt.recipe_id FROM recipe_tags rt
                    JOIN tags t ON t.id = rt.tag_id
                    WHERE t.category='allergen' AND lower(t.name)=?
                )"""
            )
            params.append(a.lower())

    if filters.must_include:
        for ing in filters.must_include:
            wheres.append(
                "r.id IN (SELECT recipe_id FROM ingredients WHERE lower(name) LIKE ?)"
            )
            params.append(f"%{ing.lower()}%")

    if filters.must_avoid:
        for ing in filters.must_avoid:
            wheres.append(
                "r.id NOT IN (SELECT recipe_id FROM ingredients WHERE lower(name) LIKE ?)"
            )
            params.append(f"%{ing.lower()}%")

    if filters.dietary:
        for d in filters.dietary:
            wheres.append(
                """r.id IN (
                    SELECT rt.recipe_id FROM recipe_tags rt
                    JOIN tags t ON t.id = rt.tag_id
                    WHERE t.category='dietary' AND lower(t.name)=?
                )"""
            )
            params.append(d.lower())

    if joins:
        sql += " " + " ".join(set(joins))
    if wheres:
        sql += " WHERE " + " AND ".join(wheres)
    sql += " GROUP BY r.id"

    return list(db.execute(sql, params).fetchall())


def _recent_plan_recipe_ids(db: sqlite3.Connection, last_n_plans: int) -> set[str]:
    sql = """SELECT mpr.recipe_id FROM meal_plan_recipes mpr
             JOIN meal_plans mp ON mp.id = mpr.meal_plan_id
             WHERE mp.locked = 1
             ORDER BY mp.created_at DESC
             LIMIT ?"""
    rows = db.execute(sql, (last_n_plans * 10,)).fetchall()
    return {r["recipe_id"] for r in rows}


def _cuisine_for(db, recipe_id) -> str | None:
    row = db.execute(
        """SELECT t.name FROM tags t JOIN recipe_tags rt ON rt.tag_id = t.id
           WHERE rt.recipe_id = ? AND t.category = 'cuisine' LIMIT 1""",
        (recipe_id,),
    ).fetchone()
    return row["name"] if row else None


def _course_for(db, recipe_id) -> str | None:
    row = db.execute(
        """SELECT t.name FROM tags t JOIN recipe_tags rt ON rt.tag_id = t.id
           WHERE rt.recipe_id = ? AND t.category = 'course' LIMIT 1""",
        (recipe_id,),
    ).fetchone()
    return row["name"] if row else None


def generate_draft(
    db: sqlite3.Connection, n: int, filters: SelectionFilters | None = None,
) -> Draft:
    filters = filters or SelectionFilters()
    candidates = _candidate_query(db, filters)
    recent = _recent_plan_recipe_ids(db, filters.recent_plan_history)

    scored: list[tuple[int, str, dict]] = []
    for row in candidates:
        score, reason = _score_recipe(row, recent, n, filters.deprioritize_recent)
        scored.append((score, reason, dict(row)))
    scored.sort(key=lambda x: x[0], reverse=True)

    picks: list[Pick] = []

    for score, reason, row in scored:
        if len(picks) >= n:
            break
        cuisine = _cuisine_for(db, row["id"])
        course = _course_for(db, row["id"])
        if filters.variety:
            if cuisine and (cuisine, course) in {(p.cuisine, p.course) for p in picks}:
                continue
        picks.append(Pick(
            recipe_id=row["id"], title=row["title"], slug=row["slug"],
            cuisine=cuisine, course=course, score=score, reason=reason,
        ))

    if len(picks) < n and filters.variety:
        used_ids = {p.recipe_id for p in picks}
        for score, reason, row in scored:
            if len(picks) >= n:
                break
            if row["id"] in used_ids:
                continue
            picks.append(Pick(
                recipe_id=row["id"], title=row["title"], slug=row["slug"],
                cuisine=_cuisine_for(db, row["id"]), course=_course_for(db, row["id"]),
                score=score, reason=reason,
            ))

    return Draft(picks=picks, candidates_considered=len(scored))


def swap_pick(
    db: sqlite3.Connection,
    current_pick_ids: list[str],
    index_to_replace: int,
    filters: SelectionFilters,
    prefer_cuisine: str | None = None,
) -> Pick | None:
    """Return a single replacement pick that isn't already in the plan."""
    f = SelectionFilters(
        cuisines=[prefer_cuisine] if prefer_cuisine else filters.cuisines,
        courses=filters.courses,
        max_total_min=filters.max_total_min,
        exclude_allergens=filters.exclude_allergens,
        dietary=filters.dietary,
        must_include=filters.must_include,
        must_avoid=filters.must_avoid,
        variety=False,
        recent_plan_history=filters.recent_plan_history,
        deprioritize_recent=filters.deprioritize_recent,
        exclude_recent_days=filters.exclude_recent_days,
    )
    candidates = _candidate_query(db, f)
    recent = _recent_plan_recipe_ids(db, f.recent_plan_history)
    scored = []
    for row in candidates:
        if row["id"] in current_pick_ids:
            continue
        score, reason = _score_recipe(
            row, recent, n=len(current_pick_ids),
            deprioritize_recent=filters.deprioritize_recent,
        )
        scored.append((score, reason, dict(row)))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    score, reason, row = scored[0]
    return Pick(
        recipe_id=row["id"], title=row["title"], slug=row["slug"],
        cuisine=_cuisine_for(db, row["id"]), course=_course_for(db, row["id"]),
        score=score, reason=reason,
    )

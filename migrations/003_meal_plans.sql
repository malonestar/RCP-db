-- rcpdb schema v3 — meal plans

CREATE TABLE meal_plans (
    id                  TEXT PRIMARY KEY,
    name                TEXT NOT NULL,
    start_date          TEXT,
    end_date            TEXT,
    shopping_list_json  TEXT,
    notes               TEXT,
    locked              INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_meal_plans_locked ON meal_plans(locked, created_at);

CREATE TABLE meal_plan_recipes (
    id                  TEXT PRIMARY KEY,
    meal_plan_id        TEXT NOT NULL REFERENCES meal_plans(id) ON DELETE CASCADE,
    recipe_id           TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    position            INTEGER NOT NULL,
    planned_for_date    TEXT,
    meal_slot           TEXT NOT NULL DEFAULT 'dinner',
    servings_override   INTEGER,
    selection_reason    TEXT
);

CREATE INDEX idx_mpr_plan ON meal_plan_recipes(meal_plan_id, position);
CREATE INDEX idx_mpr_recipe ON meal_plan_recipes(recipe_id);

PRAGMA user_version = 3;

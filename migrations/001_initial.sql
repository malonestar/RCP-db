-- rcpdb schema v1

CREATE TABLE recipes (
    id              TEXT PRIMARY KEY,
    slug            TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    source_url      TEXT,
    source_domain   TEXT,
    description     TEXT,
    prep_min        INTEGER,
    cook_min        INTEGER,
    total_min       INTEGER,
    servings        INTEGER,
    author          TEXT,
    hero_image_path TEXT,
    ai_summary      TEXT,
    difficulty      INTEGER,
    raw_html_gz     BLOB,
    raw_parsed_json TEXT,
    notes           TEXT,
    favorite        INTEGER NOT NULL DEFAULT 0,
    jessie_favorite INTEGER NOT NULL DEFAULT 0,
    times_made      INTEGER NOT NULL DEFAULT 0,
    last_made_at    TEXT,
    last_made_by    TEXT,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_recipes_source_url ON recipes(source_url) WHERE source_url IS NOT NULL;
CREATE INDEX idx_recipes_last_made_at ON recipes(last_made_at);
CREATE INDEX idx_recipes_favorite ON recipes(favorite, jessie_favorite);

CREATE TABLE ingredients (
    id          TEXT PRIMARY KEY,
    recipe_id   TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    raw_text    TEXT NOT NULL,
    quantity    REAL,
    unit        TEXT,
    name        TEXT NOT NULL,
    prep_note   TEXT,
    section     TEXT,
    aisle       TEXT
);

CREATE INDEX idx_ingredients_recipe ON ingredients(recipe_id);
CREATE INDEX idx_ingredients_name ON ingredients(name);

CREATE TABLE steps (
    id              TEXT PRIMARY KEY,
    recipe_id       TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    position        INTEGER NOT NULL,
    text            TEXT NOT NULL,
    timer_minutes   INTEGER,
    image_path      TEXT
);

CREATE INDEX idx_steps_recipe ON steps(recipe_id);

CREATE TABLE tags (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    category    TEXT NOT NULL
);

CREATE TABLE recipe_tags (
    recipe_id   TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    tag_id      TEXT NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (recipe_id, tag_id)
);

CREATE TABLE recipe_photos (
    id              TEXT PRIMARY KEY,
    recipe_id       TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    path            TEXT NOT NULL,
    caption         TEXT,
    uploaded_by     TEXT,
    uploaded_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_recipe_photos_recipe ON recipe_photos(recipe_id);

CREATE VIRTUAL TABLE recipes_fts USING fts5(
    recipe_id UNINDEXED,
    title,
    description,
    ai_summary,
    ingredients,
    steps,
    tags
);

PRAGMA user_version = 1;

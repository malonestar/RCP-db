"""Settings loaded from environment + .env."""
from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RCPDB_", env_file=".env", extra="ignore")

    data_dir: Path = Path("./data")
    auth_mode: str = "tailnet-or-lan"  # or "open" for local dev
    anthropic_api_key: str = ""
    log_level: str = "INFO"

    # Logged-in NYT Cooking session, formatted as "name1=val1; name2=val2; ...".
    # Required to bypass Cloudflare on cooking.nytimes.com. Empty = no auth,
    # NYT URLs will continue to 403. See spec doc for capture recipe.
    nyt_cookie: str = ""

    @property
    def db_path(self) -> Path:
        return self.data_dir / "rcpdb.sqlite"

    @property
    def images_dir(self) -> Path:
        return self.data_dir / "images"

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def triggers_path(self) -> Path:
        return self.data_dir / "triggers.yaml"

    @property
    def pantry_staples_path(self) -> Path:
        return self.data_dir / "pantry_staples.yaml"


def get_settings() -> Settings:
    s = Settings()
    if not s.anthropic_api_key:
        s.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    return s

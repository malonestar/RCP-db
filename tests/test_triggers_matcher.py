from pathlib import Path

from rcpdb.triggers.loader import load_triggers
from rcpdb.triggers.matcher import MatchContext, match_triggers


DEFAULT_TRIGGERS = Path(__file__).resolve().parent.parent / "data" / "triggers.yaml.default"


def _ts():
    return load_triggers(DEFAULT_TRIGGERS)


def test_pasta_search_fires_on_search_term():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="search", search_term="pasta carbonara"),
    )]
    assert "pasta_search" in fired


def test_pasta_search_fires_on_pasta_tag():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="recipe_view", tags=["pasta"]),
    )]
    assert "pasta_search" in fired


def test_cheese_tax_fires_on_ingredient():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="recipe_view", ingredient_names=["cheddar cheese"]),
    )]
    assert "cheese_tax" in fired


def test_dairy_blessing_fires_on_dairy_heavy_tag():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="recipe_view", tags=["dairy-heavy"]),
    )]
    assert "dairy_blessing" in fired


def test_dairy_blessing_fires_on_search_for_butter():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="search", search_term="butter chicken"),
    )]
    assert "dairy_blessing" in fired


def test_kale_fires_on_kale_ingredient():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="recipe_view", ingredient_names=["lacinato kale"]),
    )]
    assert "kale_warning" in fired


def test_no_match_for_clean_recipe():
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="recipe_view", tags=["vegan"], ingredient_names=["tofu"]),
    )]
    assert fired == []


def test_fires_on_event_filter_excludes_search_for_recipe_only_trigger():
    # cheese_tax has fires_on=[recipe_view] only
    fired = [t.id for t in match_triggers(
        _ts(), MatchContext(event="search", ingredient_names=["cheese"]),
    )]
    assert "cheese_tax" not in fired

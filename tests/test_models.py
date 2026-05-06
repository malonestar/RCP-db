from rcpdb.models import Recipe


def test_recipe_to_dict_round_trip():
    r = Recipe(id="abc", slug="test", title="Test")
    d = r.to_dict()
    assert d["id"] == "abc"
    assert d["title"] == "Test"
    assert d["favorite"] is False


def test_recipe_from_row():
    row = {
        "id": "abc", "slug": "test", "title": "Test", "favorite": 1,
        "jessie_favorite": 0, "times_made": 5, "source_url": None,
        "source_domain": None, "description": None, "prep_min": None,
        "cook_min": None, "total_min": None, "servings": None, "author": None,
        "hero_image_path": None, "ai_summary": None, "difficulty": None,
        "notes": None, "last_made_at": None, "last_made_by": None,
        "created_at": "2026-05-06T00:00:00Z", "updated_at": "2026-05-06T00:00:00Z",
    }
    r = Recipe.from_row(row)
    assert r.favorite is True
    assert r.times_made == 5

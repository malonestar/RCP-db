from unittest.mock import MagicMock, patch

from rcpdb.ingestion.enrichment import Enrichment, enrich


def test_no_api_key_returns_failure():
    e = enrich("X", [], [], api_key="")
    assert e.success is False


def test_enrich_parses_json():
    fake_block = MagicMock()
    fake_block.text = (
        '{"cuisine":["Italian"],"course":"main","ai_summary":"a. b.",'
        '"auto_trigger_tags":["pasta"],"ingredient_aisles":{"basil":"produce"}}'
    )
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.enrichment.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        e = enrich("Pasta", ["basil"], ["boil water"], api_key="sk-x")
    assert e.success is True
    assert "Italian" in e.cuisine
    assert e.course == "main"
    assert "pasta" in e.auto_trigger_tags
    assert e.ingredient_aisles["basil"] == "produce"


def test_enrich_handles_failure():
    fake_block = MagicMock()
    fake_block.text = "not json"
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.enrichment.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        e = enrich("Pasta", ["basil"], [], api_key="sk-x")
    assert e.success is False

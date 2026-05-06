from unittest.mock import MagicMock, patch

from rcpdb.ingestion.llm_parse import LLMParsed, llm_parse


def test_no_api_key_returns_failure():
    p = llm_parse("some text", api_key="")
    assert p.success is False


def test_llm_parse_handles_json_response():
    fake_block = MagicMock()
    fake_block.text = '{"title":"Test","ingredient_lines":["1 cup flour"]}'
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.llm_parse.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        p = llm_parse("text", api_key="sk-test")
    assert p.success is True
    assert p.title == "Test"
    assert p.ingredient_lines == ["1 cup flour"]


def test_llm_parse_handles_fenced_code_block():
    fake_block = MagicMock()
    fake_block.text = '```json\n{"title":"Pancakes","ingredient_lines":["flour"]}\n```'
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.llm_parse.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        p = llm_parse("text", api_key="sk-test")
    assert p.success is True
    assert p.title == "Pancakes"


def test_llm_parse_returns_failure_on_empty_title():
    fake_block = MagicMock()
    fake_block.text = '{"title":""}'
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.llm_parse.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        p = llm_parse("text", api_key="sk-test")
    assert p.success is False


def test_llm_parse_returns_failure_on_bad_json():
    fake_block = MagicMock()
    fake_block.text = "not valid json"
    fake_msg = MagicMock(content=[fake_block])
    with patch("rcpdb.ingestion.llm_parse.Anthropic") as cli:
        cli.return_value.messages.create.return_value = fake_msg
        p = llm_parse("text", api_key="sk-test")
    assert p.success is False

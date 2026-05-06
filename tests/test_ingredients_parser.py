from rcpdb.ingestion.ingredients import parse_line


def test_parse_with_quantity_and_unit():
    p = parse_line("2 tbsp olive oil")
    assert p.quantity == 2.0
    assert p.unit == "tbsp"
    assert "olive oil" in p.name.lower()


def test_parse_with_prep_note():
    p = parse_line("1 cup chopped onions, divided")
    assert p.quantity == 1.0
    # pint's short form is 'cp' for cup; long form is 'cup'. Either is acceptable.
    assert p.unit in {"cup", "cups", "c", "cp"}
    assert "onion" in p.name.lower()
    assert p.prep_note  # non-empty
    assert "divid" in p.prep_note.lower()


def test_parse_count_unit_returns_none():
    p = parse_line("1 large lemon, zested")
    assert p.quantity == 1.0
    assert p.unit is None  # count items have no unit
    assert "lemon" in p.name.lower()


def test_parse_to_taste():
    p = parse_line("Salt, to taste")
    assert p.raw_text == "Salt, to taste"
    assert p.quantity is None
    assert "salt" in p.name.lower()
    # 'to taste' should land in prep_note via comment
    assert p.prep_note and "taste" in p.prep_note.lower()


def test_parse_empty_returns_empty():
    p = parse_line("")
    assert p.name == ""
    assert p.quantity is None

import pytest

from rcpdb.planning.units import (
    UnitFamily, canonical, family, friendly, sum_quantities,
)


def test_canonical_volume():
    qty, fam = canonical(2.0, "tbsp")
    assert fam is UnitFamily.VOLUME
    assert pytest.approx(qty, rel=1e-3) == 29.574


def test_canonical_weight():
    qty, fam = canonical(1.0, "lb")
    assert fam is UnitFamily.WEIGHT
    assert pytest.approx(qty, rel=1e-3) == 453.592


def test_canonical_count():
    qty, fam = canonical(3.0, None)
    assert fam is UnitFamily.COUNT
    assert qty == 3.0


def test_canonical_unknown_unit():
    qty, fam = canonical(1.0, "pinch")
    assert fam is UnitFamily.UNKNOWN


def test_family_dispatch():
    assert family("cup") is UnitFamily.VOLUME
    assert family("oz") is UnitFamily.WEIGHT
    assert family("") is UnitFamily.COUNT
    assert family("dash") is UnitFamily.UNKNOWN


def test_sum_quantities_volume():
    out = sum_quantities([(2.0, "tbsp"), (1.0, "tbsp"), (0.5, "cup")])
    assert "volume" in out
    canonical_total, friendly_str = out["volume"]
    # 3 tbsp + 0.5 cup ≈ 162.65 ml
    assert pytest.approx(canonical_total, rel=1e-3) == 3 * 14.787 + 0.5 * 236.588


def test_sum_skips_unknown():
    out = sum_quantities([(1.0, "pinch"), (1.0, "tbsp")])
    assert "volume" in out
    assert "unknown" not in out


def test_friendly_volume_picks_natural_unit():
    s = friendly(240.0, UnitFamily.VOLUME)
    assert "cup" in s.lower()


def test_friendly_weight_lb():
    s = friendly(900.0, UnitFamily.WEIGHT)
    assert "lb" in s.lower()


def test_friendly_weight_oz():
    s = friendly(60.0, UnitFamily.WEIGHT)
    assert "oz" in s.lower()


def test_friendly_count():
    s = friendly(3.0, UnitFamily.COUNT)
    assert s == "3"

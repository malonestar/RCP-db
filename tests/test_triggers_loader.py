import os
import time
from pathlib import Path

from rcpdb.triggers.loader import TriggerSet, load_triggers


DEFAULT_TRIGGERS = Path(__file__).resolve().parent.parent / "data" / "triggers.yaml.default"


def test_load_default():
    ts = load_triggers(DEFAULT_TRIGGERS)
    assert isinstance(ts, TriggerSet)
    assert ts.default_cooldown == 600
    ids = [t.id for t in ts.triggers]
    assert "pasta_search" in ids
    assert "dairy_blessing" in ids
    assert "cheese_tax" in ids
    assert "kale_warning" in ids


def test_per_trigger_cooldown_overrides_default():
    ts = load_triggers(DEFAULT_TRIGGERS)
    pasta = next(t for t in ts.triggers if t.id == "pasta_search")
    cheese = next(t for t in ts.triggers if t.id == "cheese_tax")
    assert pasta.cooldown_seconds == 1200
    assert cheese.cooldown_seconds == 600  # uses default


def test_hot_reload(tmp_path: Path):
    p = tmp_path / "triggers.yaml"
    p.write_text("defaults: { cooldown_seconds: 100 }\ntriggers: []\n", encoding="utf-8")
    ts = load_triggers(p)
    assert ts.default_cooldown == 100

    time.sleep(0.05)
    p.write_text("defaults: { cooldown_seconds: 200 }\ntriggers: []\n", encoding="utf-8")
    os.utime(p, None)
    ts2 = load_triggers(p)
    assert ts2.default_cooldown == 200

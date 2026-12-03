"""Tarjimalar to'liqligini tekshiradi: python tests/test_i18n.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.i18n import LANGS, S
from src.problems import CATS


def test_complete():
    for k, v in S.items():
        for l in LANGS:
            assert v.get(l), f"{k}: '{l}' tarjimasi yo'q"
    for k in CATS:
        assert f"cat_{k}" in S and f"adv_{k}" in S
    for lv in ("none", "low", "mid", "high"):
        assert f"lvl_{lv}" in S
    used = set()
    for f in [ROOT / "app.py", *(ROOT / "src").glob("*.py")]:
        used |= set(re.findall(r"""(?:\b_|tr\([^,()]+,\s*)\(?["']([a-z][a-z_0-9]+)["']""", f.read_text(encoding="utf-8")))
    missing = {u for u in used if u not in S and not u.endswith("_") and not u.endswith("_pct") and re.match(r"^(about|tagline|map|mode|d|q|rep|cat|adv|lvl|col|err|res|map|kml|csv|login|video|folder|pair|lan|thr|progress|srt|interval|skip|max|start|stress|dry|weed|drop|min|settings|demo|theme|open|table|sections|advice|more|no|total|changed|st)_", u)}
    assert not missing, f"i18n da yo'q kalitlar: {missing}"
    # format parametrlari uch tilda bir xil bo'lishi kerak
    for k, v in S.items():
        sets = [set(re.findall(r"{(\w+)}", v[l])) for l in LANGS]
        assert sets[0] == sets[1] == sets[2], f"{k}: format parametrlari mos emas {sets}"


if __name__ == "__main__":
    test_complete()
    print("OK: i18n")

"""Tezkor sinov: python tests/test_smoke.py  (yoki: pytest)"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.pipeline import run
from src.synthetic import generate_samples


def test_pipeline():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        truth = generate_samples(tmp / "t1", tmp / "t2", n=6, seed=7)
        res = run(tmp / "t1", tmp / "t2", tmp / "out", verbose=False)
        found = {r.name: r.changed for r in res}
        assert found == truth, f"Kutilgan {truth}, topilgan {found}"
        assert (tmp / "out" / "report.json").exists() and (tmp / "out" / "report.txt").exists()
        assert json.loads((tmp / "out" / "report.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    test_pipeline()
    print("OK: barcha sinovlar muvaffaqiyatli otdi")

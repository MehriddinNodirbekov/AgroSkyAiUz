"""Muammo turlarini aniqlash va video bo'laklash sinovi: python tests/test_problems.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.field_scan import list_images, scan_frames, scan_video
from src.synthetic import generate_problem_frames, make_demo_video


def test_frames():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        truth = generate_problem_frames(tmp / "frames", n_each=3, seed=11)
        res = scan_frames(list_images(tmp / "frames"), tmp / "out")
        got = {r["file"]: r["key"] for r in res["rows"]}
        bad = {k: (truth[k], got[k]) for k in truth if truth[k] != got[k]}
        print("natija:", res["counts"], "| xatolar:", bad)
        assert not bad, bad
        assert (tmp / "out" / "report.csv").exists()
        assert all(r["lat"] is not None for r in res["rows"]), "EXIF GPS o'qilmadi"
        import xml.etree.ElementTree as ET
        ET.parse(tmp / "out" / "problems.kml")
        for d in (tmp / "out" / "2_sorted").iterdir():
            assert d.is_dir()


def test_video():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        v = make_demo_video(tmp / "demo.mp4")
        res = scan_video(v, tmp / "out", interval_sec=2.0)
        print("video:", res["video_info"], res["counts"])
        assert res["video_info"]["saved"] >= 8
        assert all(r["lat"] is not None for r in res["rows"]), "SRT GPS o'qilmadi"
        assert res["counts"]["suvsizlik"] > 0 and res["counts"]["begona_ot"] > 0


if __name__ == "__main__":
    test_frames()
    test_video()
    print("OK")

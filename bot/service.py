"""Tahlil qatlami: Telegramga bog'liq emas, shuning uchun alohida sinab ko'rsa bo'ladi."""
import csv
import io
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from src.config import Config
from src.detect import analyze_pair
from src.field_scan import scan_video
from src.geo import exif_gps
from src.problems import PROBLEM_KEYS, Thresholds, analyze_frame, annotate
from src.report import _panel, overlay

# Sezgirlik rejimlari: (suvsizlik %, quruq tuproq %, begona o't %)
PRESETS = {
    "sens": (5.0, 18.0, 5.0),   # sezgir: kichik muammoni ham ushlaydi
    "std": (8.0, 25.0, 8.0),    # standart
    "tough": (12.0, 35.0, 12.0),  # bardoshli: faqat aniq muammolar
}


def thresholds(preset="std"):
    s, d, w = PRESETS.get(preset, PRESETS["std"])
    return Thresholds(stress_pct=s, dry_soil_pct=d, weed_pct=w)


def decode(data: bytes):
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("bad image")
    return img


def jpg(img, q=90) -> bytes:
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])
    if not ok:
        raise ValueError("encode failed")
    return buf.tobytes()


@dataclass
class PhotoOut:
    info: dict
    image: bytes
    th: Thresholds
    gps: tuple = None


def analyze_photo(data: bytes, preset="std", lang="uz") -> PhotoOut:
    img = decode(data)
    th = thresholds(preset)
    info, masks, small = analyze_frame(img, th)
    gps = None
    try:  # EXIF faqat "fayl sifatida" yuborilganda saqlanadi
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(data)
            tmp = f.name
        gps = exif_gps(tmp)
    except Exception:
        pass
    finally:
        try:
            Path(tmp).unlink()
        except Exception:
            pass
    return PhotoOut(info, jpg(annotate(small, info, masks, lang)), th, gps)


@dataclass
class PairOut:
    res: object
    panel: bytes
    overlay: bytes


def analyze_two(b1: bytes, b2: bytes, preset="std") -> PairOut:
    cfg = Config()
    if preset == "sens":
        cfg.exg_drop_thr, cfg.changed_min_percent = 0.10, 0.3
    elif preset == "tough":
        cfg.exg_drop_thr, cfg.changed_min_percent = 0.22, 1.0
    res = analyze_pair("pair", decode(b1), decode(b2), cfg)
    ov = overlay(res)
    return PairOut(res, jpg(_panel(res, ov), 88), jpg(ov))


@dataclass
class VideoOut:
    counts: dict
    total: int
    info: dict
    worst: list = field(default_factory=list)   # [(key, pct, jpg_bytes)]
    csv_bytes: bytes = b""
    kml_bytes: bytes = b""
    txt_bytes: bytes = b""


def analyze_video(video_path, preset="std", lang="uz", interval=2.0, max_frames=60, progress=None,
                  work_root=None, keep_worst=4) -> VideoOut:
    work = Path(tempfile.mkdtemp(prefix="agrosky_", dir=work_root))
    try:
        res = scan_video(video_path, work, interval_sec=interval, max_frames=max_frames,
                         th=thresholds(preset), progress=progress, lang=lang)
        rows = res["rows"]
        # eng og'ir kadrlar: muammo foizi bo'yicha
        probs = sorted((r for r in rows if r["key"] in PROBLEM_KEYS), key=lambda r: -r["problem_pct"])
        worst = []
        for r in probs[:keep_worst]:
            p = work / r["saved_as"]
            if p.exists():
                worst.append((r["key"], r["problem_pct"], p.read_bytes()))
        rd = lambda n: (work / n).read_bytes() if (work / n).exists() else b""
        return VideoOut(res["counts"], len(rows), res.get("video_info", {}), worst,
                        rd("report.csv"), rd("problems.kml"), rd("report.txt"))
    finally:
        shutil.rmtree(work, ignore_errors=True)

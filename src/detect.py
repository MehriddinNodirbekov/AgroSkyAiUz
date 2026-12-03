"""O'zgarish va zararlangan zonalarni aniqlash."""
from dataclasses import dataclass, field
import cv2
import numpy as np

from .align import align, normalize_illumination
from .config import Config
from .diagnostics import diagnose
from .indices import exg, gaussian, vegetation_threshold


@dataclass
class PairResult:
    name: str
    changed: bool
    severity: str
    damaged_percent: float
    growth_percent: float
    hotspot_count: int
    veg_area_percent: float
    align_method: str
    hotspots: list = field(default_factory=list)
    valid_percent: float = 100.0
    notes: list = field(default_factory=list)
    # vizualizatsiya uchun massivlar (JSON ga yozilmaydi)
    img1: np.ndarray = None
    img2_aligned: np.ndarray = None
    drop_map: np.ndarray = None
    mask: np.ndarray = None

    def to_dict(self):
        return {k: v for k, v in self.__dict__.items()
                if k not in ("img1", "img2_aligned", "drop_map", "mask")}


def _resize_max(img, max_side):
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    return cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA) if s < 1 else img


def _severity(p, cfg):
    if p < cfg.changed_min_percent:
        return "none"
    if p < 5:
        return "low"
    if p < 15:
        return "mid"
    return "high"


def analyze_pair(name: str, img1: np.ndarray, img2: np.ndarray, cfg: Config) -> PairResult:
    orig1, orig2 = img1, img2
    img1 = _resize_max(img1, cfg.max_side)
    img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]), interpolation=cv2.INTER_AREA)

    a2, valid, method = align(img1, img2, cfg.border_erode)
    a2 = normalize_illumination(img1, a2, valid)

    e1 = gaussian(exg(img1), cfg.blur_sigma)
    e2 = gaussian(exg(a2), cfg.blur_sigma)
    thr = vegetation_threshold(e1, cfg.veg_thr_min, cfg.veg_thr_max)
    veg1 = (e1 > thr) & valid
    drop = e1 - e2

    raw = ((drop > cfg.exg_drop_thr) & veg1).astype(np.uint8)
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, k_open)
    raw = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, k_close)

    n, lab, stats, cent = cv2.connectedComponentsWithStats(raw, connectivity=8)
    mask = np.zeros_like(raw)
    hotspots = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < cfg.min_blob_area:
            continue
        mask[lab == i] = 1
        x, y, w, h = (int(stats[i, j]) for j in range(4))
        hotspots.append({"id": len(hotspots) + 1, "area_px": area,
                         "centroid": [round(float(cent[i][0]), 1), round(float(cent[i][1]), 1)],
                         "bbox": [x, y, w, h],
                         "mean_exg_drop": round(float(drop[lab == i].mean()), 3)})

    veg_px = max(int(veg1.sum()), 1)
    dmg_pct = 100.0 * float(mask.sum()) / veg_px
    growth = ((-drop > cfg.exg_drop_thr) & valid & (~veg1)).sum()
    growth_pct = 100.0 * float(growth) / max(int((valid & ~veg1).sum()), 1)
    changed = dmg_pct >= cfg.changed_min_percent and len(hotspots) > 0

    res = PairResult(name=name, changed=bool(changed), severity=_severity(dmg_pct, cfg),
                      damaged_percent=round(dmg_pct, 2), growth_percent=round(growth_pct, 2),
                      hotspot_count=len(hotspots),
                      veg_area_percent=round(100.0 * veg_px / max(int(valid.sum()), 1), 1),
                      align_method=method, hotspots=hotspots,
                      valid_percent=round(100.0 * float(valid.mean()), 1),
                      img1=img1, img2_aligned=a2, drop_map=drop, mask=mask.astype(bool))
    res.notes = diagnose(orig1, orig2, res)
    return res

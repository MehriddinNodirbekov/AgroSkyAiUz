"""Hisobot: belgilangan rasm, panel, JSON / CSV / TXT (t1/t2 rejimi)."""
import csv
import json
from pathlib import Path
import cv2
import numpy as np
from .i18n import tr
from .io_utils import imwrite_u


def overlay(res):
    img = res.img2_aligned.copy()
    red = np.zeros_like(img)
    red[..., 2] = 255
    m = res.mask
    img[m] = (0.55 * img[m] + 0.45 * red[m]).astype(np.uint8)
    cnts, _ = cv2.findContours(res.mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img, cnts, -1, (0, 0, 255), 2)
    for h in res.hotspots:
        x, y, _, _ = h["bbox"]
        cv2.putText(img, f"#{h['id']}", (x, max(y - 4, 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(img, f"Damaged: {res.damaged_percent:.1f}%  Hotspots: {res.hotspot_count}",
                (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def _panel(res, ov):
    h = 320

    def fit(im):
        return cv2.resize(im, (int(im.shape[1] * h / im.shape[0]), h), interpolation=cv2.INTER_AREA)

    heat = np.clip((res.drop_map + 0.5) / 1.3, 0, 1)
    heat = cv2.applyColorMap((heat * 255).astype(np.uint8), cv2.COLORMAP_JET)
    tiles = []
    for im, title in ((res.img1, "t1"), (res.img2_aligned, "t2 aligned"), (heat, "ExG drop"), (ov, "result")):
        t = fit(im).copy()
        cv2.rectangle(t, (0, 0), (t.shape[1], 22), (0, 0, 0), -1)
        cv2.putText(t, title, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(t)
    return cv2.hconcat(tiles)


def save_pair(res, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    ov = overlay(res)
    imwrite_u(out_dir / f"{res.name}_overlay.png", ov)
    imwrite_u(out_dir / f"{res.name}_panel.png", _panel(res, ov))


def write_reports(results, out_dir: Path, lang="uz"):
    out_dir.mkdir(parents=True, exist_ok=True)
    data = [r.to_dict() for r in results]
    (out_dir / "report.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    cols = ["name", "changed", "severity", "damaged_percent", "growth_percent",
            "hotspot_count", "veg_area_percent", "align_method"]
    with open(out_dir / "report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader(); w.writerows(data)
    ch = [r for r in results if r.changed]
    lines = ["AGROSKY AI - CROP CHANGE REPORT", "=" * 40, f"Pairs: {len(results)}", f"Changed: {len(ch)}",
             f"Unchanged: {len(results) - len(ch)}", ""]
    for r in sorted(results, key=lambda r: -r.damaged_percent):
        lines.append(f"[{'CHANGED' if r.changed else 'normal '}] {r.name}: damaged {r.damaged_percent:.2f}% "
                     f"({tr(lang, 'lvl_' + r.severity)}), hotspots: {r.hotspot_count}, alignment: {r.align_method}")
        for h in r.hotspots:
            lines.append(f"      #{h['id']}: {h['area_px']} px, center={h['centroid']}, ExG drop={h['mean_exg_drop']}")
        for lvl, key, params in r.notes:
            if lvl != "ok":
                lines.append(f"      ! [{lvl}] {tr(lang, key, **params)}")
    (out_dir / "report.txt").write_text("\n".join(lines), encoding="utf-8")

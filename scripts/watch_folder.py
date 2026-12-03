"""Dron rasmlari papkaga tushishi bilan avtomatik tahlil qiladi (yarim avtomatik integratsiya).
Papkaga bir xil nomli t1 va t2 rasm tushsa, tahlil qilinadi va live_report.csv ga qo'shiladi.
Rasmlar telefon/planshetdan Wi-Fi, bulut (Google Drive, Syncthing) yoki SD karta orqali tushishi mumkin.

  python scripts/watch_folder.py --t1 data/sample_t1 --t2 data/sample_t2
  python scripts/watch_folder.py --once      # bir marta tekshirib chiqadi
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import Config
from src.detect import analyze_pair
from src.report import save_pair

EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def index(d):
    return {p.stem: p for p in Path(d).iterdir() if p.suffix.lower() in EXT}


def stable(p, wait=1.0):
    """Fayl hali yozilayotgan bo'lmasligi uchun o'lchami o'zgarmayotganini tekshiradi."""
    s1 = p.stat().st_size
    time.sleep(wait)
    return s1 == p.stat().st_size and s1 > 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t1", default=str(ROOT / "data/sample_t1"))
    ap.add_argument("--t2", default=str(ROOT / "data/sample_t2"))
    ap.add_argument("--out", default=str(ROOT / "outputs/live"))
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "live_report.csv"
    done = set()
    if csv_path.exists():
        done = {r["name"] for r in csv.DictReader(open(csv_path, encoding="utf-8"))}
    cols = ["time", "name", "changed", "severity", "damaged_percent", "hotspot_count", "warnings"]
    if not csv_path.exists():
        csv.writer(open(csv_path, "w", newline="", encoding="utf-8")).writerow(cols)
    print(f"Kuzatilmoqda: {a.t1}  va  {a.t2}  (to'xtatish: Ctrl+C)")
    while True:
        i1, i2 = index(a.t1), index(a.t2)
        for n in sorted((set(i1) & set(i2)) - done):
            if not (stable(i1[n]) and stable(i2[n])):
                continue
            im1, im2 = cv2.imread(str(i1[n])), cv2.imread(str(i2[n]))
            if im1 is None or im2 is None:
                continue
            r = analyze_pair(n, im1, im2, Config())
            save_pair(r, out / "pairs")
            warns = "; ".join(t for l, t in r.notes if l in ("warn", "error"))
            with open(csv_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([time.strftime("%Y-%m-%d %H:%M:%S"), n, r.changed, r.severity,
                                        r.damaged_percent, r.hotspot_count, warns])
            done.add(n)
            print(("!!! O'ZGARISH  " if r.changed else "    normal     ") + f"{n}: {r.damaged_percent:.2f}%  o'choq={r.hotspot_count}" + (f"  [{warns}]" if warns else ""))
        if a.once:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTo'xtatildi.")

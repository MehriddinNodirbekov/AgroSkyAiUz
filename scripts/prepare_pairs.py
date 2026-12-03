"""Ikki uchish (flight) rasmlarini t1/t2 juftliklariga tayyorlaydi.
Dron fayllari har uchishda har xil nomlanadi (DJI_0001...), shuning uchun ularni
tartib bo'yicha bir xil nomga (wp_001, wp_002...) o'zgartirib nusxalaydi.
Shart: ikkala uchish bir xil marshrut (waypoint) bo'yicha, bir xil sonda rasm olgan.

  python scripts/prepare_pairs.py --flight1 "D:\\uchish_may" --flight2 "D:\\uchish_iyun"
"""
import argparse
import shutil
from pathlib import Path

EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
ROOT = Path(__file__).resolve().parent.parent


def imgs(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in EXT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flight1", required=True, help="birinchi (eski) uchish papkasi")
    ap.add_argument("--flight2", required=True, help="ikkinchi (yangi) uchish papkasi")
    ap.add_argument("--t1", default=str(ROOT / "data/sample_t1"))
    ap.add_argument("--t2", default=str(ROOT / "data/sample_t2"))
    a = ap.parse_args()
    f1, f2 = imgs(a.flight1), imgs(a.flight2)
    if len(f1) != len(f2):
        raise SystemExit(f"Rasmlar soni teng emas: {len(f1)} va {len(f2)}. Marshrut bir xil bo'lishi kerak.")
    for d in (a.t1, a.t2):
        Path(d).mkdir(parents=True, exist_ok=True)
        for old in Path(d).glob("wp_*"):
            old.unlink()
    for i, (p1, p2) in enumerate(zip(f1, f2), 1):
        shutil.copy(p1, Path(a.t1) / f"wp_{i:03d}{p1.suffix.lower()}")
        shutil.copy(p2, Path(a.t2) / f"wp_{i:03d}{p2.suffix.lower()}")
    print(f"{len(f1)} juftlik tayyorlandi -> {a.t1} va {a.t2}")


if __name__ == "__main__":
    main()

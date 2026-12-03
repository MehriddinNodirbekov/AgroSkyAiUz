"""Butun jarayon: juftliklarni topish -> tahlil -> saralash -> hisobot."""
import shutil
from pathlib import Path
import cv2

from .config import Config
from .io_utils import imread_u
from .detect import analyze_pair
from .report import save_pair, write_reports

EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


def _index(folder: Path):
    return {p.stem: p for p in sorted(folder.iterdir()) if p.suffix.lower() in EXT}


def run(t1_dir, t2_dir, out_dir, cfg: Config = None, verbose=True):
    cfg = cfg or Config()
    t1_dir, t2_dir, out_dir = Path(t1_dir), Path(t2_dir), Path(out_dir)
    a, b = _index(t1_dir), _index(t2_dir)
    names = sorted(set(a) & set(b))
    if not names:
        raise SystemExit(f"Juftlik topilmadi: {t1_dir} va {t2_dir} da bir xil nomli rasmlar kerak.")
    for miss in sorted(set(a) ^ set(b)):
        print(f"[ogohlantirish] juftligi yo'q, o'tkazib yuborildi: {miss}")

    if out_dir.exists():
        for child in out_dir.iterdir():
            if child.name == ".gitkeep":
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    sel = out_dir / "selected_changed"
    results = []
    for n in names:
        i1, i2 = imread_u(a[n]), imread_u(b[n])
        if i1 is None or i2 is None:
            print(f"[ogohlantirish] o'qib bo'lmadi: {n}"); continue
        r = analyze_pair(n, i1, i2, cfg)
        save_pair(r, out_dir / "pairs")
        if r.changed:
            sel.mkdir(parents=True, exist_ok=True)
            shutil.copy(a[n], sel / f"{n}_t1{a[n].suffix}")
            shutil.copy(b[n], sel / f"{n}_t2{b[n].suffix}")
            shutil.copy(out_dir / "pairs" / f"{n}_overlay.png", sel / f"{n}_overlay.png")
        results.append(r)
        if verbose:
            print(f"{'*' if r.changed else ' '} {n:12s} zararlangan={r.damaged_percent:6.2f}%  ochoq={r.hotspot_count}  [{r.severity}]  ({r.align_method})")
    write_reports(results, out_dir)
    if verbose:
        print(f"\nOzgarish topilgan: {sum(r.changed for r in results)}/{len(results)}  ->  {out_dir}")
    return results

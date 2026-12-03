"""AgroSky AI - buyruq satri (t1/t2 solishtirish).

  python main.py --demo                       # sintetik rasmlar yaratib, darhol sinaydi
  python main.py --t1 data/sample_t1 --t2 data/sample_t2 --out outputs
"""
import argparse
from pathlib import Path

from src.config import Config
from src.pipeline import run
from src.synthetic import generate_samples

ROOT = Path(__file__).parent


def main():
    p = argparse.ArgumentParser(description="Ekin o'zgarishi va zararlanishni aniqlash")
    p.add_argument("--demo", action="store_true", help="sintetik namuna rasmlar yaratib ishga tushirish")
    p.add_argument("--t1", default=str(ROOT / "data/sample_t1"), help="eski (t1) rasmlar papkasi")
    p.add_argument("--t2", default=str(ROOT / "data/sample_t2"), help="yangi (t2) rasmlar papkasi")
    p.add_argument("--out", default=str(ROOT / "outputs"), help="natijalar papkasi")
    p.add_argument("--n", type=int, default=6, help="demo rasm juftliklari soni")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--drop-thr", type=float, default=None, help="ExG pasayish chegarasi (default 0.15)")
    p.add_argument("--min-percent", type=float, default=None, help="'ozgargan' deb hisoblash uchun min %%")
    a = p.parse_args()

    cfg = Config()
    if a.drop_thr is not None:
        cfg.exg_drop_thr = a.drop_thr
    if a.min_percent is not None:
        cfg.changed_min_percent = a.min_percent
    if a.demo:
        generate_samples(a.t1, a.t2, n=a.n, seed=a.seed)
        print(f"Sintetik {a.n} juftlik yaratildi: {a.t1}, {a.t2}\n")
    run(a.t1, a.t2, a.out, cfg)


if __name__ == "__main__":
    main()

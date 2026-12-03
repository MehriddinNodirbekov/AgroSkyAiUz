"""Tashqi rasmsiz test uchun sintetik 'dala' rasmlari generatori.
Har bir juftlik: t1 (sog'lom) va t2 (siljigan, burilgan, yorug'lik boshqacha, ba'zilarida zararlangan dog'lar)."""
import json
from pathlib import Path
import cv2
import numpy as np


def _base_field(h, w, rng):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    img = np.zeros((h, w, 3), np.float32)
    img[:] = (0.16, 0.46, 0.14)  # RGB: yashil ekin
    img *= (0.85 + 0.15 * (0.5 + 0.5 * np.sin(xx * 2 * np.pi / 14)))[..., None]  # ekin qatorlari
    nz = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 3)
    img *= (1 + 0.10 * nz / (nz.std() + 1e-6))[..., None]
    y0 = int(rng.integers(h // 4, h // 2)); img[y0:y0 + 14, :] = (0.45, 0.36, 0.26)   # tuproq yo'l
    x0 = int(rng.integers(w // 2, 3 * w // 4)); img[:, x0:x0 + 10] = (0.42, 0.34, 0.25)
    img = np.ascontiguousarray(img)
    for _ in range(6):  # daraxtlar
        cv2.circle(img, (int(rng.integers(20, w - 20)), int(rng.integers(20, h - 20))),
                   int(rng.integers(8, 16)), (0.05, 0.22, 0.06), -1)
    for _ in range(500):  # mayda belgilar (moslashtirish uchun xarakterli nuqtalar)
        c = float(rng.choice([0.08, 0.7]))
        cv2.circle(img, (int(rng.integers(0, w)), int(rng.integers(0, h))), int(rng.integers(1, 4)), (c, c, c), -1)
    return img


def _damage(img, rng, k):
    h, w = img.shape[:2]
    out = img.copy()
    for _ in range(k):
        m = np.zeros((h, w), np.uint8)
        cv2.ellipse(m, (int(rng.integers(100, w - 100)), int(rng.integers(100, h - 100))),
                    (int(rng.integers(20, 50)), int(rng.integers(15, 40))),
                    float(rng.integers(0, 180)), 0, 360, 255, -1)
        a = (cv2.GaussianBlur(m, (0, 0), 5).astype(np.float32) / 255 * 0.95)[..., None]
        out = out * (1 - a) + np.array((0.55, 0.45, 0.20), np.float32) * a
    return out


def generate_samples(t1_dir, t2_dir, n=6, size=640, seed=42):
    t1_dir, t2_dir = Path(t1_dir), Path(t2_dir)
    for d in (t1_dir, t2_dir):
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("field_*.png"):
            f.unlink()
    rng = np.random.default_rng(seed)
    truth = {}
    to_bgr = lambda x: cv2.cvtColor((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    for i in range(1, n + 1):
        name = f"field_{i:02d}"
        base = _base_field(size, size, rng)
        changed = i % 2 == 0
        t2 = _damage(base, rng, int(rng.integers(2, 5))) if changed else base.copy()
        M = cv2.getRotationMatrix2D((size / 2, size / 2), float(rng.uniform(-3, 3)), 1.0)
        M[:, 2] += rng.uniform(-12, 12, 2)
        t2 = cv2.warpAffine(t2, M, (size, size), borderMode=cv2.BORDER_REFLECT)
        t2 = t2 * rng.uniform(0.82, 1.18, 3).astype(np.float32) + rng.normal(0, 0.01, t2.shape).astype(np.float32)
        cv2.imwrite(str(t1_dir / f"{name}.png"), to_bgr(base))
        cv2.imwrite(str(t2_dir / f"{name}.png"), to_bgr(t2))
        truth[name] = changed
    (t1_dir.parent / "sample_truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return truth


# ---------------- Muammo turlari bo'yicha sintetik kadrlar (test/demo uchun) ----------------
def _noise_region(h, w, rng, frac, sigma=40):
    n = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigma)
    m = (n >= np.quantile(n, 1 - frac)).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), 3)[..., None]


def _problem_frame(kind, size, rng):
    img = _base_field(size, size, rng)
    fine = rng.normal(0, 1, (size, size, 1)).astype(np.float32)
    if kind == "suvsizlik":
        a = _noise_region(size, size, rng, 0.22) * 0.92
        img = img * (1 - a) + np.array((0.62, 0.55, 0.18), np.float32) * (1 + 0.05 * fine) * a
    elif kind == "quruq_tuproq":
        a = _noise_region(size, size, rng, 0.40, sigma=60) * 0.97
        img = img * (1 - a) + np.array((0.78, 0.70, 0.58), np.float32) * (1 + 0.05 * fine) * a
    elif kind == "begona_ot":
        a = _noise_region(size, size, rng, 0.20, sigma=35)
        img = img * (1 - a) + np.array((0.42, 0.64, 0.16), np.float32) * (1 + 0.22 * fine) * a
    return np.clip(img, 0, 1)


def _save_with_gps(path, rgb_u8, lat, lon):
    from PIL import Image

    def dms(v):
        d = int(v); m = int((v - d) * 60); return (float(d), float(m), round((v - d - m / 60) * 3600, 3))

    ex = Image.Exif()
    ex[0x8825] = {1: "N", 2: dms(lat), 3: "E", 4: dms(lon)}
    Image.fromarray(rgb_u8).save(str(path), quality=92, exif=ex)


def generate_problem_frames(out_dir, n_each=2, size=640, seed=5):
    """Har bir muammo turidan n_each ta sintetik kadr yaratadi. Qaytaradi: {fayl: tur}."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("frame_*.jpg"):
        f.unlink()
    rng = np.random.default_rng(seed)
    kinds = ["muammosiz", "suvsizlik", "quruq_tuproq", "begona_ot"] * n_each
    rng.shuffle(kinds)
    truth = {}
    for i, k in enumerate(kinds, 1):
        img = _problem_frame(k, size, rng)
        name = f"frame_{i:04d}.jpg"
        _save_with_gps(out_dir / name, (img * 255).astype(np.uint8), 39.1030 + 0.0006 * (i // 3), 66.8678 + 0.0008 * (i % 3))
        truth[name] = k
    (out_dir.parent / "problem_truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return truth


def make_demo_video(path, seconds=24, fps=10, seed=3):
    """Dron videosiga o'xshash sintetik video: katta 'dala' bo'ylab siljiydi."""
    rng = np.random.default_rng(seed)
    kinds = ["muammosiz", "suvsizlik", "begona_ot", "quruq_tuproq", "muammosiz", "suvsizlik"]
    strip = np.vstack([_problem_frame(k, 640, rng) for k in kinds])
    strip = cv2.cvtColor((strip * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    H, n = strip.shape[0], int(seconds * fps)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (640, 480))
    if not w.isOpened():
        path = path.with_suffix(".avi")
        w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (640, 480))
    for i in range(n):
        y = int(i * (H - 480) / max(n - 1, 1))
        w.write(strip[y:y + 480])
    w.release()
    with open(path.with_suffix(".srt"), "w", encoding="utf-8") as f:  # DJI uslubidagi GPS fayli
        for i in range(int(seconds)):
            lat, lon = 39.1030 + 0.00004 * i, 66.8678 + 0.00002 * i
            f.write(f"{i + 1}\n00:00:{i:02d},000 --> 00:00:{i:02d},999\n[latitude: {lat:.6f}] [longitude: {lon:.6f}] [rel_alt: 40.0]\n\n"
                    if i < 60 else "")
    return path

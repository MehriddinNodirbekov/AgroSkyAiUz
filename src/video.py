"""Videodan kadrlarni ajratib olish (eng aniq kadrni tanlab)."""
from pathlib import Path
import cv2
from .io_utils import imwrite_u


def sharpness(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    s = 480 / max(g.shape)
    if s < 1:
        g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def extract_frames(video_path, out_dir, interval_sec=2.0, start_sec=0.0, end_sec=0.0,
                   max_frames=200, min_sharp=0.0, progress=None):
    """Har `interval_sec` soniyalik oynadan eng aniq kadrni saqlaydi.
    Qaytaradi: (kadr yo'llari ro'yxati, info lug'ati)."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Videoni ochib bo'lmadi: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(1, int(round(interval_sec * fps)))
    start = int(start_sec * fps)
    end = total - int(end_sec * fps) if total > 0 else 10 ** 12
    if start > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    saved, skipped = [], 0
    idx, win, best = start, 0, None

    def flush():
        nonlocal best, win, skipped
        if best is not None:
            s, frame, i = best
            if s >= min_sharp:
                p = out_dir / f"frame_{len(saved) + 1:04d}_t{i / fps:07.1f}s.jpg"
                imwrite_u(p, frame)
                saved.append(p)
            else:
                skipped += 1
        best, win = None, 0

    while idx < end and len(saved) < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        s = sharpness(frame)
        if best is None or s > best[0]:
            best = (s, frame, idx)
        win += 1
        idx += 1
        if win >= step:
            flush()
        if progress and total and idx % 15 == 0:
            progress(min(1.0, (idx - start) / max(end - start, 1)))
    if win >= max(step // 2, 1) and len(saved) < max_frames:
        flush()
    cap.release()
    info = {"fps": round(fps, 2), "duration_s": round(total / fps, 1) if total else None,
            "total_frames": total, "saved": len(saved), "skipped_blurry": skipped}
    return saved, info

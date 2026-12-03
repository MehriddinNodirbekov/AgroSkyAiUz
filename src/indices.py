"""Yashillik indeksi (ExG) va yordamchi funksiyalar (faqat numpy + OpenCV)."""
import cv2
import numpy as np


def gaussian(arr, sigma):
    return cv2.GaussianBlur(arr.astype(np.float32), (0, 0), sigma)


def exg(bgr: np.ndarray) -> np.ndarray:
    """Chromatic ExG = 2g - r - b (kanal / yig'indi): yorug'lik o'zgarishiga chidamli."""
    f = bgr.astype(np.float32) + 1e-6
    n = f / f.sum(axis=2, keepdims=True)
    return 2 * n[..., 1] - n[..., 2] - n[..., 0]


def otsu_threshold(x, bins=256):
    hist, edges = np.histogram(x.ravel(), bins=bins)
    c = (edges[:-1] + edges[1:]) / 2.0
    w1 = np.cumsum(hist)
    w2 = np.cumsum(hist[::-1])[::-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        m1 = np.cumsum(hist * c) / w1
        m2 = (np.cumsum((hist * c)[::-1]) / w2[::-1])[::-1]
    var = w1[:-1] * w2[1:] * (m1[:-1] - m2[1:]) ** 2
    return float(c[:-1][np.nanargmax(var)])


def vegetation_threshold(e: np.ndarray, lo: float, hi: float) -> float:
    try:
        t = otsu_threshold(e)
    except Exception:
        t = lo
    return float(np.clip(t, lo, hi))

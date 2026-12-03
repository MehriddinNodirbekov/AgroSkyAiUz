"""Rasmlarni moslashtirish (siljish/burilish) va yorug'likni tenglashtirish."""
import cv2
import numpy as np


def _sane(H: np.ndarray) -> bool:
    det = np.linalg.det(H[:2, :2])
    return 0.7 < det < 1.4 and abs(H[2, 0]) < 1e-3 and abs(H[2, 1]) < 1e-3


def _orb_homography(ref_g, mov_g):
    orb = cv2.ORB_create(4000)
    k1, d1 = orb.detectAndCompute(ref_g, None)
    k2, d2 = orb.detectAndCompute(mov_g, None)
    if d1 is None or d2 is None or len(k1) < 20 or len(k2) < 20:
        return None
    matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d2, d1)
    matches = sorted(matches, key=lambda m: m.distance)[:500]
    if len(matches) < 12:
        return None
    src = np.float32([k2[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
    dst = np.float32([k1[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
    H, inl = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
    if H is None or inl is None or int(inl.sum()) < 10 or not _sane(H):
        return None
    return H


def _ecc_homography(ref_g, mov_g):
    warp = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5)
    try:
        _, warp = cv2.findTransformECC(ref_g.astype(np.float32), mov_g.astype(np.float32),
                                       warp, cv2.MOTION_EUCLIDEAN, crit, None, 5)
    except cv2.error:
        return None
    H = np.vstack([warp, [0, 0, 1]]).astype(np.float64)
    return np.linalg.inv(H)  # ECC: ref->mov; bizga mov->ref kerak


def align(ref: np.ndarray, mov: np.ndarray, erode: int = 7):
    """mov rasmni ref ga moslashtiradi. Qaytaradi: (aligned, valid_mask, method)."""
    h, w = ref.shape[:2]
    rg = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    mg = cv2.cvtColor(mov, cv2.COLOR_BGR2GRAY)
    method, H = "orb-homography", _orb_homography(rg, mg)
    if H is None:
        method, H = "ecc-euclidean", _ecc_homography(rg, mg)
    if H is None:
        return mov.copy(), np.ones((h, w), bool), "none"
    aligned = cv2.warpPerspective(mov, H, (w, h), flags=cv2.INTER_LINEAR)
    valid = cv2.warpPerspective(np.full((h, w), 255, np.uint8), H, (w, h)) > 250
    if erode > 0:
        k = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * erode + 1, 2 * erode + 1))
        valid = cv2.erode(valid.astype(np.uint8), k).astype(bool)
    return aligned, valid, method


def normalize_illumination(ref: np.ndarray, mov: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Har bir kanal medianasini ref ga tenglashtiradi (yorug'lik farqini yumshatish)."""
    out = mov.astype(np.float32)
    for c in range(3):
        m1 = np.median(ref[..., c][valid]) if valid.any() else 1.0
        m2 = np.median(mov[..., c][valid]) if valid.any() else 1.0
        out[..., c] *= (m1 + 1e-6) / (m2 + 1e-6)
    return np.clip(out, 0, 255).astype(np.uint8)

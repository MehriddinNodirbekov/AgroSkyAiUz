"""Diagnostika: tahlil nima uchun ishonchsiz bo'lishi mumkinligini aytadi.
Xabar: (daraja, kalit, parametrlar). Matn src/i18n.py dan olinadi. Daraja: ok / info / warn / error."""
import cv2


def _sharpness(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    s = 800 / max(g.shape)
    if s < 1:
        g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def diagnose(o1, o2, res):
    n = []
    if o1.shape[:2] != o2.shape[:2]:
        n.append(("warn", "d_size", dict(w1=o1.shape[1], h1=o1.shape[0], w2=o2.shape[1], h2=o2.shape[0])))
    if res.align_method == "none":
        n.append(("error", "d_align_fail", {}))
    elif res.align_method == "ecc-euclidean":
        n.append(("warn", "d_align_ecc", {}))
    if res.valid_percent < 70:
        n.append(("warn", "d_overlap", dict(p=round(res.valid_percent))))
    means = []
    for label, im in (("t1", o1), ("t2", o2)):
        m = float(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).mean())
        means.append(m)
        if m < 50:
            n.append(("warn", "d_dark", dict(label=label, m=round(m))))
        elif m > 205:
            n.append(("warn", "d_over", dict(label=label, m=round(m))))
        if _sharpness(im) < 40:
            n.append(("warn", "d_blur", dict(label=label)))
    if min(means) > 0 and max(means) / min(means) > 1.3:
        n.append(("info", "d_light_diff", {}))
    if res.veg_area_percent < 10:
        n.append(("warn", "d_veg_low", dict(p=round(res.veg_area_percent))))
    if res.damaged_percent > 40:
        n.append(("warn", "d_dmg_high", dict(p=round(res.damaged_percent))))
    if res.growth_percent > 10:
        n.append(("info", "d_growth", dict(p=round(res.growth_percent))))
    if not n:
        n.append(("ok", "d_ok", {}))
    return n

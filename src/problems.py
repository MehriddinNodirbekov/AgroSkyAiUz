"""Bitta kadr (rasm) bo'yicha muammo turlarini aniqlash: rang va shakl asosidagi taxminiy usul.

Muhim: bu oddiy RGB kamera uchun evristika. Natijalar "ehtimoliy"; real dala rasmlarida
chegaralarni (Thresholds) sozlash kerak. Kasallik/zararkunandani aniq ajratib bo'lmaydi."""
from dataclasses import dataclass
import cv2
import numpy as np

from .i18n import tr

# kalit: (papka nomi, rasmdagi rang BGR). Matnlar src/i18n.py da (cat_<kalit>, adv_<kalit>).
CATS = {
    "suvsizlik": ("01_suvsizlik", (0, 165, 255)),
    "quruq_tuproq": ("02_quruq_tuproq", (255, 140, 0)),
    "begona_ot": ("03_begona_ot", (255, 0, 255)),
    "muammosiz": ("04_muammosiz", (0, 200, 0)),
    "sifatsiz": ("05_sifatsiz", (128, 128, 128)),
}
PROBLEM_KEYS = ("suvsizlik", "quruq_tuproq", "begona_ot")


@dataclass
class Thresholds:
    stress_pct: float = 8.0      # sarg'aygan/qurigan o'simlik rasmning shu %idan ko'p bo'lsa
    dry_soil_pct: float = 25.0   # ochiq quruq tuproq shu %dan ko'p bo'lsa
    weed_pct: float = 8.0        # begona o't ehtimoli shu %dan ko'p bo'lsa
    weed_de: float = 14.0        # o'simlik rangidan og'ish (Lab) chegarasi
    min_sharp: float = 25.0      # undan past -> xira kadr
    dark_v: float = 45.0         # o'rtacha yorqinlik shundan past -> qorong'i kadr
    max_side: int = 800


def _quality(img_small, bgr_gray, th):
    hsv_v = float(cv2.cvtColor(img_small, cv2.COLOR_BGR2HSV)[..., 2].mean())
    if hsv_v < th.dark_v:
        return "q_dark"
    if hsv_v > 240:
        return "q_over"
    if cv2.Laplacian(bgr_gray, cv2.CV_64F).var() < th.min_sharp:
        return "q_blur"
    return ""


def analyze_frame(bgr, th: Thresholds = None):
    th = th or Thresholds()
    h, w = bgr.shape[:2]
    s = th.max_side / max(h, w)
    img = cv2.resize(bgr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA) if s < 1 else bgr.copy()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(img, (5, 5), 0)
    hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    total = float(H.size)

    green = (H >= 35) & (H <= 90) & (S >= 40) & (V >= 40)
    stressed = (H >= 18) & (H < 35) & (S >= 70) & (V >= 90)
    dry_soil = (H >= 5) & (H < 35) & (S >= 15) & (S <= 95) & (V >= 150)

    # begona o't: yashil o'simlik ichida asosiy rangdan sezilarli farq qiluvchi dog'lar
    weed = np.zeros_like(green)
    if green.sum() > 0.05 * total:
        lab = cv2.cvtColor(blur.astype(np.float32) / 255.0, cv2.COLOR_BGR2Lab)
        lab = cv2.GaussianBlur(lab, (0, 0), 7)
        med = np.array([np.median(lab[..., c][green]) for c in range(3)])
        d = lab - med
        de = np.sqrt((0.5 * d[..., 0]) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)
        cand = (de > th.weed_de) & green
        cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN,
                                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        n, lab_i, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] >= 0.003 * total:
                weed[lab_i == i] = True

    masks = {"suvsizlik": stressed, "quruq_tuproq": dry_soil, "begona_ot": weed}
    pct = {k: round(100.0 * float(m.sum()) / total, 2) for k, m in masks.items()}
    thr = {"suvsizlik": th.stress_pct, "quruq_tuproq": th.dry_soil_pct, "begona_ot": th.weed_pct}

    quality = _quality(img, gray, th)
    ratios = {k: pct[k] / thr[k] for k in PROBLEM_KEYS if pct[k] >= thr[k]}
    if quality:
        primary, level = "sifatsiz", ""
    elif ratios:
        primary = max(ratios, key=ratios.get)
        r = ratios[primary]
        level = "low" if r < 2 else ("mid" if r < 4 else "high")
    else:
        primary, level = "muammosiz", ""

    info = {"primary": primary, "level": level, "quality_issue": quality,
            "primary_pct": pct.get(primary, 0.0),
            "suvsizlik_pct": pct["suvsizlik"], "quruq_tuproq_pct": pct["quruq_tuproq"],
            "begona_ot_pct": pct["begona_ot"], "green_pct": round(100.0 * float(green.sum()) / total, 1),
            "flagged": [k for k in PROBLEM_KEYS if k in ratios]}
    return info, masks, img


def annotate(img, info, masks, lang="uz"):
    """Rasmga muammoli joylarni chizadi. cv2.putText faqat lotin harflarini chizadi, shuning uchun
    yozuv uz/en tilida (ru tanlansa en)."""
    out = img.copy()
    for k in PROBLEM_KEYS:
        if k in info["flagged"] or info["primary"] == k:
            m = masks[k]
            col = np.zeros_like(out)
            col[:] = CATS[k][1]
            out[m] = (0.55 * out[m] + 0.45 * col[m]).astype(np.uint8)
            cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(out, cnts, -1, CATS[k][1], 2)
    L = "uz" if lang == "uz" else "en"
    txt = tr(L, "cat_" + info["primary"])
    if info["primary"] in PROBLEM_KEYS:
        txt += f"  {info['primary_pct']:.0f}% ({tr(L, 'lvl_' + info['level'])})"
    elif info["quality_issue"]:
        txt += f": {tr(L, info['quality_issue'])}"
    (tw, _th), _bl = cv2.getTextSize("AgroSky AI", cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
    cv2.putText(out, "AgroSky AI", (out.shape[1] - tw - 8, out.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                (255, 255, 255), 1, cv2.LINE_AA)
    cv2.rectangle(out, (0, 0), (out.shape[1], 28), (0, 0, 0), -1)
    cv2.putText(out, txt, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    return out

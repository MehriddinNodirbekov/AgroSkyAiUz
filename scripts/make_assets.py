"""AgroSky AI logotipi: SVG + PNG + ICO yaratadi.  python scripts/make_assets.py
Ranglarni o'zgartirmoqchi bo'lsangiz, pastdagi konstantalarni tahrirlang."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets"
SKY_TOP, SKY_BOT = (14, 165, 233), (125, 211, 252)      # osmon
HILL_TOP, HILL_BOT = (34, 197, 94), (21, 128, 61)       # dala
C_AGRO, C_SKY, C_AI = (34, 197, 94), (56, 189, 248), (148, 163, 184)

# ---- geometriya (512x512) ----
HILL = [(0, 360), (180, 300), (330, 340), (430, 366), (512, 330)]   # M p0 Q c p1 Q c p2
LEAF_L = ((256, 320), (196, 318), (158, 246), (236, 236))           # p0, c1, tip, c2
LEAF_R = ((256, 290), (318, 288), (358, 208), (276, 200))
STEM = ((256, 404), (256, 238), 16)
ARC = ((110, 190), (256, 60), (412, 128))
DOT = ((412, 128), 18)


def bez2(p0, c, p1, n=28):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in np.linspace(0, 1, n)]


def leaf_pts(l):
    p0, c1, tip, c2 = l
    return bez2(p0, c1, tip) + bez2(tip, c2, p0)


def hill_pts():
    h = HILL
    return bez2(h[0], h[1], h[2]) + bez2(h[2], h[3], h[4]) + [(512, 512), (0, 512)]


def gradient(size, top, bot, y0=0, y1=None):
    y1 = y1 or size
    ys = np.clip((np.arange(size) - y0) / max(y1 - y0, 1), 0, 1)[:, None, None]
    arr = np.array(top)[None, None, :] * (1 - ys) + np.array(bot)[None, None, :] * ys
    return Image.fromarray(np.broadcast_to(arr, (size, size, 3)).astype(np.uint8), "RGB")


def render_icon(size=512, ss=4):
    S = size * ss
    k = S / 512.0
    sc = lambda pts: [(x * k, y * k) for x, y in pts]
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(112 * k), fill=255)
    base.paste(gradient(S, SKY_TOP, SKY_BOT, 0, int(340 * k)), (0, 0), mask)
    hm = Image.new("L", (S, S), 0)
    ImageDraw.Draw(hm).polygon(sc(hill_pts()), fill=255)
    hm = Image.composite(hm, Image.new("L", (S, S), 0), mask)
    base.paste(gradient(S, HILL_TOP, HILL_BOT, int(300 * k), S), (0, 0), hm)
    d = ImageDraw.Draw(base)
    (x0, y0), (x1, y1), w = STEM
    d.line(sc([(x0, y0), (x1, y1)]), fill="white", width=int(w * k))
    for (x, y) in ((x0, y0), (x1, y1)):
        r = w * k / 2
        d.ellipse((x * k - r, y * k - r, x * k + r, y * k + r), fill="white")
    d.polygon(sc(leaf_pts(LEAF_L)), fill="white")
    d.polygon(sc(leaf_pts(LEAF_R)), fill="white")
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.line(sc(bez2(*ARC)), fill=(255, 255, 255, 200), width=int(10 * k), joint="curve")
    (cx, cy), r = DOT
    ld.ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=(255, 255, 255, 255))
    base = Image.alpha_composite(base, layer)
    return base.resize((size, size), Image.LANCZOS)


def font(size):
    for f in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def render_wide(h=160):
    icon = render_icon(h)
    f1, f2 = font(int(h * 0.50)), font(int(h * 0.30))
    t1, t2 = "Agro", "Sky"
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1, w2 = tmp.textlength(t1, font=f1), tmp.textlength(t2, font=f1)
    wa = tmp.textlength("AI", font=f2)
    W = int(h + 24 + w1 + w2 + 14 + wa + 8)
    img = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    img.paste(icon, (0, 0), icon)
    d = ImageDraw.Draw(img)
    x, y = h + 24, int(h * 0.20)
    d.text((x, y), t1, font=f1, fill=C_AGRO + (255,))
    d.text((x + w1, y), t2, font=f1, fill=C_SKY + (255,))
    d.text((x + w1 + w2 + 14, y + int(h * 0.04)), "AI", font=f2, fill=C_AI + (255,))
    return img


def svg_icon():
    h, (l, r) = HILL, (LEAF_L, LEAF_R)
    hill = f"M{h[0][0]},{h[0][1]} Q{h[1][0]},{h[1][1]} {h[2][0]},{h[2][1]} Q{h[3][0]},{h[3][1]} {h[4][0]},{h[4][1]} L512,512 L0,512 Z"
    leaf = lambda q: f"M{q[0][0]},{q[0][1]} Q{q[1][0]},{q[1][1]} {q[2][0]},{q[2][1]} Q{q[3][0]},{q[3][1]} {q[0][0]},{q[0][1]} Z"
    (x0, y0), (x1, y1), w = STEM
    a = ARC
    c = lambda t: "#%02x%02x%02x" % t
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="340" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{c(SKY_TOP)}"/><stop offset="1" stop-color="{c(SKY_BOT)}"/></linearGradient>
<linearGradient id="hill" x1="0" y1="300" x2="0" y2="512" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{c(HILL_TOP)}"/><stop offset="1" stop-color="{c(HILL_BOT)}"/></linearGradient>
<clipPath id="r"><rect width="512" height="512" rx="112"/></clipPath>
</defs>
<g clip-path="url(#r)"><rect width="512" height="512" fill="url(#sky)"/><path d="{hill}" fill="url(#hill)"/></g>
<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#fff" stroke-width="{w}" stroke-linecap="round"/>
<path d="{leaf(l)}" fill="#fff"/><path d="{leaf(r)}" fill="#fff"/>
<path d="M{a[0][0]},{a[0][1]} Q{a[1][0]},{a[1][1]} {a[2][0]},{a[2][1]}" fill="none" stroke="#fff" stroke-opacity=".78" stroke-width="10" stroke-linecap="round"/>
<circle cx="{DOT[0][0]}" cy="{DOT[0][1]}" r="{DOT[1]}" fill="#fff"/>
</svg>'''


def svg_wide():
    inner = svg_icon().replace('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">', '<g>').replace("</svg>", "</g>")
    c = lambda t: "#%02x%02x%02x" % t
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1300 512" width="650" height="256">'
            f'{inner}<text x="570" y="330" font-family="Segoe UI,Arial,Helvetica,sans-serif" font-weight="700" font-size="260">'
            f'<tspan fill="{c(C_AGRO)}">Agro</tspan><tspan fill="{c(C_SKY)}">Sky</tspan>'
            f'<tspan fill="{c(C_AI)}" font-size="140" dx="14">AI</tspan></text></svg>')


def main():
    OUT.mkdir(exist_ok=True)
    icon = render_icon(512)
    icon.save(OUT / "icon.png")
    icon.resize((192, 192), Image.LANCZOS).save(OUT / "icon_192.png")
    icon.save(OUT / "agrosky.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    render_wide(160).save(OUT / "logo_wide.png")
    (OUT / "logo.svg").write_text(svg_icon(), encoding="utf-8")
    (OUT / "logo_wide.svg").write_text(svg_wide(), encoding="utf-8")
    print("Tayyor:", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()

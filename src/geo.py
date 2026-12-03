"""GPS: rasm EXIF'idan va DJI .srt faylidan koordinata olish, KML (Google Earth / My Maps) yozish."""
import bisect
import re
from pathlib import Path
from xml.sax.saxutils import escape


def _dms(v):
    d, m, s = (float(x) for x in v)
    return d + m / 60.0 + s / 3600.0


def exif_gps(path):
    """(lat, lon) yoki None."""
    try:
        from PIL import Image
        gps = Image.open(path).getexif().get_ifd(0x8825)
        if not gps or 2 not in gps or 4 not in gps:
            return None
        lat, lon = _dms(gps[2]), _dms(gps[4])
        if str(gps.get(1, "N")).upper().startswith("S"):
            lat = -lat
        if str(gps.get(3, "E")).upper().startswith("W"):
            lon = -lon
        return lat, lon
    except Exception:
        return None


_TIME = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->")
_LAT = re.compile(r"latitude\s*[:=]\s*(-?\d+\.\d+)", re.I)
_LON = re.compile(r"longitude\s*[:=]\s*(-?\d+\.\d+)", re.I)
_OLD = re.compile(r"GPS\s*\(\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)")  # eski DJI: GPS(lon, lat, alt)


def parse_srt(path):
    """DJI .srt -> [(sekund, lat, lon), ...] (vaqt bo'yicha tartiblangan)."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    track = []
    for block in re.split(r"\n\s*\n", text):
        t = _TIME.search(block)
        if not t:
            continue
        h, m, s, ms = (int(x) for x in t.groups())
        sec = h * 3600 + m * 60 + s + ms / (10 ** len(t.group(4)))
        la, lo = _LAT.search(block), _LON.search(block)
        if la and lo:
            track.append((sec, float(la.group(1)), float(lo.group(1))))
            continue
        old = _OLD.search(block)
        if old:
            track.append((sec, float(old.group(2)), float(old.group(1))))
    return sorted(track)


def find_srt(video_path):
    v = Path(video_path)
    for ext in (".srt", ".SRT", ".Srt"):
        p = v.with_suffix(ext)
        if p.exists():
            return p
    return None


def nearest(track, t):
    if not track:
        return None
    i = bisect.bisect_left([x[0] for x in track], t)
    cands = [track[j] for j in (i - 1, i) if 0 <= j < len(track)]
    best = min(cands, key=lambda x: abs(x[0] - t))
    return best[1], best[2]


def frame_time(name):
    m = re.search(r"_t(\d+(?:\.\d+)?)s", name)
    return float(m.group(1)) if m else None


def write_kml(rows, cats, path, label_of):
    """rows: lat/lon bor qatorlar. cats: {kalit: (papka, BGR rang)}. label_of(kalit) -> matn."""
    pts = [r for r in rows if r.get("lat") is not None and r.get("lon") is not None]
    if not pts:
        return None
    icon = "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png"
    styles = []
    for k, (_f, (b, g, r)) in cats.items():
        styles.append(f'<Style id="{k}"><IconStyle><color>ff{b:02x}{g:02x}{r:02x}</color><scale>1.1</scale>'
                      f'<Icon><href>{icon}</href></Icon></IconStyle></Style>')
    marks = []
    for r in pts:
        desc = f"{label_of(r['key'])} ({r['problem_pct']}%)"
        marks.append(f"<Placemark><name>{escape(r['file'])}</name><description>{escape(desc)}</description>"
                     f"<styleUrl>#{r['key']}</styleUrl><Point><coordinates>{r['lon']},{r['lat']},0</coordinates></Point></Placemark>")
    kml = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           "<name>AgroSky AI</name>" + "".join(styles) + "".join(marks) + "</Document></kml>")
    Path(path).write_text(kml, encoding="utf-8")
    return path

"""Kadrlar to'plamini tahlil qilib, muammo turlari bo'yicha papkalarga ajratadi va hisobot yozadi."""
import csv
import json
from pathlib import Path

from .ai_agent import AISettings, analyze_image, flatten
from .geo import exif_gps, find_srt, frame_time, nearest, parse_srt, write_kml
from .i18n import tr
from .io_utils import imread_u, imwrite_u
from .problems import CATS, PROBLEM_KEYS, Thresholds, analyze_frame, annotate
from .video import extract_frames

EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}


def list_images(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in EXT)


def scan_frames(frame_paths, out_dir, th: Thresholds = None, progress=None, lang="uz", srt_track=None,
                ai: AISettings = None):
    th = th or Thresholds()
    use_ai = bool(ai and ai.ready())
    ai_stats = {"used": 0, "errors": 0, "changed": 0}
    out_dir = Path(out_dir)
    sorted_dir = out_dir / "2_sorted"
    for folder, _c in CATS.values():
        (sorted_dir / folder).mkdir(parents=True, exist_ok=True)
    rows, counts = [], {k: 0 for k in CATS}
    n = len(frame_paths)
    for i, p in enumerate(frame_paths, 1):
        img = imread_u(p)
        if img is None:
            continue
        info, masks, small = analyze_frame(img, th)
        ai_res = None
        if use_ai and ai_stats["used"] < ai.max_frames and (ai.scope == "all" or info["primary"] in PROBLEM_KEYS):
            ai_res = analyze_image(img, ai, info, lang)  # AI ga asl (kichraytirilmagan) rasm yuboriladi
            ai_stats["used"] += 1
            if "error" in ai_res:
                ai_stats["errors"] += 1
            elif ai.override and ai_res["primary"] and ai_res["confidence"] >= ai.min_conf \
                    and ai_res["primary"] != info["primary"]:
                info["primary"] = ai_res["primary"]
                info["primary_pct"] = info.get(ai_res["primary"] + "_pct", 0.0)
                info["level"] = (info["level"] or "low") if info["primary"] in PROBLEM_KEYS else ""
                ai_stats["changed"] += 1
        key = info["primary"]
        folder = CATS[key][0]
        tag = f"{info['primary_pct']:02.0f}pct_" if key in PROBLEM_KEYS else ""
        new_name = f"{key}_{tag}{Path(p).stem}.jpg"
        imwrite_u(sorted_dir / folder / new_name, annotate(small, info, masks, lang))
        gps = None
        if srt_track:
            t = frame_time(Path(p).name)
            gps = nearest(srt_track, t) if t is not None else None
        if gps is None:
            gps = exif_gps(p)
        counts[key] += 1
        rows.append({"file": Path(p).name, "saved_as": f"2_sorted/{folder}/{new_name}",
                     "problem": tr(lang, "cat_" + key), "key": key, "level": info["level"],
                     "problem_pct": info["primary_pct"], "suvsizlik_pct": info["suvsizlik_pct"],
                     "quruq_tuproq_pct": info["quruq_tuproq_pct"], "begona_ot_pct": info["begona_ot_pct"],
                     "green_pct": info["green_pct"], "quality": info["quality_issue"],
                     "lat": gps[0] if gps else None, "lon": gps[1] if gps else None, **flatten(ai_res)})
        if progress:
            progress(i / n)
    kml = write_kml(rows, CATS, out_dir / "problems.kml", lambda k: tr(lang, "cat_" + k))
    _write_reports(rows, counts, out_dir, lang, bool(kml))
    return {"rows": rows, "counts": counts, "out_dir": str(out_dir), "ai_stats": ai_stats}


def scan_video(video_path, out_dir, interval_sec=2.0, start_sec=0.0, end_sec=0.0, max_frames=200,
               skip_blurry=True, th: Thresholds = None, progress=None, lang="uz", ai: AISettings = None):
    th = th or Thresholds()
    out_dir = Path(out_dir)
    half = (lambda f: progress(0.5 * f)) if progress else None
    frames, vinfo = extract_frames(video_path, out_dir / "1_frames", interval_sec, start_sec, end_sec,
                                   max_frames, th.min_sharp if skip_blurry else 0.0, half)
    if not frames:
        raise RuntimeError("No frames extracted (video too short or all frames blurry).")
    srt = find_srt(video_path)
    track = parse_srt(srt) if srt else None
    rest = (lambda f: progress(0.5 + 0.5 * f)) if progress else None
    res = scan_frames(frames, out_dir, th, rest, lang, track, ai)
    res["video_info"] = vinfo
    return res


def _write_reports(rows, counts, out_dir, lang, has_kml):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    if rows:
        with open(out_dir / "report.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    total = max(len(rows), 1)
    lines = [tr(lang, "rep_title"), "=" * 40, f"{tr(lang, 'rep_total')}: {len(rows)}", ""]
    for k, (folder, _c) in CATS.items():
        lines.append(f"{tr(lang, 'cat_' + k)}: {counts[k]} ({100 * counts[k] / total:.0f}%)  ->  2_sorted/{folder}")
        if counts[k] and k != "muammosiz":
            lines.append(f"    {tr(lang, 'adv_' + k)}")
    ai_rows = [r for r in rows if r.get("ai_summary")]
    if ai_rows:
        lines += ["", "AI:", "-" * 40]
        for r in ai_rows:
            lines.append(f"{r['file']} [{r['ai_crop']}; {r['ai_primary']} {r['ai_confidence']}]: {r['ai_summary']}")
            if r["ai_advice"]:
                lines.append(f"    -> {r['ai_advice']}")
    if has_kml:
        lines += ["", "GPS: problems.kml (Google Earth / My Maps)"]
    lines += ["", tr(lang, "rep_note")]
    (out_dir / "report.txt").write_text("\n".join(lines), encoding="utf-8")

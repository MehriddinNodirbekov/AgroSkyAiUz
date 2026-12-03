"""Ekin monitoringi - veb-interfeys (Streamlit).  Ishga tushirish: run_app.bat"""
import base64
import hmac
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src import __version__
from src.ai_agent import PROVIDERS, AISettings, load_settings, save_settings, test_connection
from src.config import Config
from src.detect import analyze_pair
from src.field_scan import list_images, scan_frames, scan_video
from src.i18n import LANGS, tr
from src.maps import build_map_html
from src.problems import CATS, Thresholds
from src.report import overlay
from src.synthetic import generate_problem_frames, generate_samples, make_demo_video

ROOT = Path(__file__).parent
OUT = Path(os.environ.get("CROP_MONITOR_HOME", str(ROOT))) / "outputs"

ASSETS = ROOT / "assets"
try:
    from PIL import Image
    _page_icon = Image.open(ASSETS / "icon_192.png")
except Exception:
    _page_icon = "🌾"
st.set_page_config(page_title="AgroSky AI", page_icon=_page_icon, layout="wide")
try:  # yon panel tepasidagi logotip (Streamlit >= 1.35)
    st.logo(str(ASSETS / "logo_wide.png"), icon_image=str(ASSETS / "icon_192.png"))
except Exception:
    pass

# Shisha (blur) uslubi: och va tungi rejimda bir xil yaxshi ko'rinadi (neytral shaffof ranglar)
st.markdown("""<style>
div[data-testid="stMetric"]{background:rgba(127,127,127,.10);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);
 border:1px solid rgba(127,127,127,.25);border-radius:16px;padding:14px 16px;box-shadow:0 4px 24px rgba(0,0,0,.08)}
section[data-testid="stSidebar"]{backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
div[data-testid="stExpander"]{border-radius:14px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
button[kind="primary"]{border-radius:12px;border:none;color:#fff;background:linear-gradient(135deg,#16a34a,#0ea5e9)}
button[kind="primary"]:hover{filter:brightness(1.08);color:#fff}
[data-testid="stAppDeployButton"],.stAppDeployButton,footer{display:none !important}
.brand{display:flex;align-items:center;gap:16px;margin:0 0 .6rem}
.brand img{width:60px;height:60px;border-radius:16px;box-shadow:0 6px 20px rgba(14,165,233,.35)}
.brand-name{font-size:2.3rem;font-weight:800;line-height:1.1;letter-spacing:-.5px}
.brand-name .ai{font-size:1.1rem;font-weight:700;color:#94a3b8;vertical-align:super;margin-left:4px}
.brand-tag{opacity:.7;font-size:1rem;margin-top:2px}
.block-container{padding-top:5rem !important}
header[data-testid="stHeader"]{background:rgba(127,127,127,.06);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px)}
div[data-testid="stNumberInput"] label{min-height:2.8rem;display:flex;align-items:flex-end}
@media (max-width:640px){.block-container{padding:4.5rem .8rem 1rem !important}.brand{gap:12px}.brand img{width:48px;height:48px}.brand-name{font-size:1.8rem}.brand-tag{font-size:.9rem}}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    lang = st.selectbox("🌐", list(LANGS), format_func=lambda k: LANGS[k], key="lang")
_ = lambda k, **kw: tr(lang, k, **kw)

# Server uchun ixtiyoriy parol: APP_PASSWORD muhit o'zgaruvchisi berilsa so'raydi
_pw = os.environ.get("APP_PASSWORD")
if _pw and not st.session_state.get("auth"):
    entered = st.text_input(_("login_pw"), type="password")
    if entered and hmac.compare_digest(entered.encode(), _pw.encode()):
        st.session_state["auth"] = True
        st.rerun()
    elif entered:
        st.error(_("login_bad"))
    st.stop()

try:
    _logo_b64 = base64.b64encode((ASSETS / "logo.svg").read_bytes()).decode()
    _logo_img = f'<img src="data:image/svg+xml;base64,{_logo_b64}" alt="AgroSky AI"/>'
except Exception:
    _logo_img = "🌾"
st.markdown(f'<div class="brand">{_logo_img}<div><div class="brand-name"><span style="color:#22c55e">Agro</span>'
            f'<span style="color:#38bdf8">Sky</span><span class="ai">AI</span></div>'
            f'<div class="brand-tag">{_("tagline")}</div></div></div>', unsafe_allow_html=True)

MODES = ["mode_video", "mode_folder", "mode_pair"]
mode = st.radio(_("mode_label"), MODES, format_func=_, horizontal=True)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


with st.sidebar:
    st.header(_("settings"))
    use_demo = st.checkbox(_("demo"), value=False, help=_("demo_help"), key="demo")
    if mode != "mode_pair":
        st.subheader(_("thr_title"))
        st.caption(_("thr_cap"))
        th = Thresholds(stress_pct=st.slider(_("stress"), 1.0, 40.0, 8.0, 1.0, key="stress"),
                        dry_soil_pct=st.slider(_("dry"), 5.0, 80.0, 25.0, 1.0, key="dry"),
                        weed_pct=st.slider(_("weed"), 1.0, 40.0, 8.0, 1.0, key="weed"))
    else:
        drop = st.slider(_("drop"), 0.05, 0.40, 0.15, 0.01, key="drop")
        min_area = st.slider(_("min_area"), 20, 1000, 150, 10, key="min_area")
        min_pct = st.slider(_("min_pct"), 0.1, 10.0, 0.5, 0.1, key="min_pct")
    ai_cfg = None
    if mode != "mode_pair":
        saved = load_settings()
        with st.expander(_("ai_title"), expanded=saved.enabled):
            st.caption(_("ai_help"))
            ai_on = st.checkbox(_("ai_enable"), value=saved.enabled, key="ai_on")
            ai_prov = st.selectbox(_("ai_provider"), PROVIDERS, key="ai_prov", format_func=lambda k: _("ai_prov_" + k),
                                   index=PROVIDERS.index(saved.provider) if saved.provider in PROVIDERS else 0)
            ai_url = st.text_input(_("ai_url"), value=saved.base_url, key="ai_url", placeholder=_("ai_url_ph"))
            ai_key = st.text_input(_("ai_key"), value=saved.api_key, key="ai_key", type="password")
            ai_model = st.text_input(_("ai_model"), value=saved.model, key="ai_model")
            ai_scope = st.radio(_("ai_scope"), ["flagged", "all"], key="ai_scope", format_func=lambda k: _("ai_scope_" + k),
                                index=0 if saved.scope == "flagged" else 1)
            ai_max = st.number_input(_("ai_max"), 1, 500, int(saved.max_frames), 1, key="ai_max")
            ai_over = st.checkbox(_("ai_override"), value=saved.override, key="ai_over")
            ai_cfg = AISettings(enabled=ai_on, provider=ai_prov, base_url=ai_url.strip(), api_key=ai_key.strip(),
                                model=ai_model.strip(), scope=ai_scope, max_frames=int(ai_max), override=ai_over)
            b1, b2 = st.columns(2)
            if b1.button(_("ai_test")):
                with st.spinner("..."):
                    ok, msg = test_connection(AISettings(**{**ai_cfg.__dict__, "enabled": True}))
                (st.success(_("ai_test_ok", m=msg)) if ok else st.error(_("ai_test_bad", e=msg)))
            if b2.button(_("ai_save")):
                try:
                    save_settings(ai_cfg)
                    st.success(_("ai_saved"))
                except Exception as e:
                    st.error(_("err", e=e))
            st.caption(_("ai_privacy"))
            if ai_on and not ai_cfg.ready():
                st.warning(_("ai_not_ready"))
    st.divider()
    if os.environ.get("CROP_LAN"):
        st.caption(_("lan_on", url=f"http://{lan_ip()}:8501"))
    else:
        st.caption(_("lan_off"))
    st.caption(_("theme_hint"))
    with st.expander(_("about_title")):
        st.write(_("about_text", v=__version__))
    st.caption(f"AgroSky AI · v{__version__}")


def open_folder(p):
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(p))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(p)])
        else:
            subprocess.Popen(["xdg-open", str(p)])
    except Exception as e:
        st.warning(_("err", e=e))


def new_session(prefix):
    return OUT / f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}"


def hexcolor(key):
    b, g, r = CATS[key][1]
    return f"#{r:02x}{g:02x}{b:02x}"


def show_scan_results(run):
    rows, counts = run["rows"], run["counts"]
    st.success(_("res_done", n=len(rows)))
    ast_ = run.get("ai_stats")
    if ast_ and ast_["used"]:
        st.info(_("ai_stats", n=ast_["used"], e=ast_["errors"], c=ast_["changed"]))
    st.write(_("res_folder", p=run["out_dir"]))
    if st.button(_("open_folder")):
        open_folder(run["out_dir"])
    vi = run.get("video_info")
    if vi:
        st.caption(_("video_info", dur=vi["duration_s"], fps=vi["fps"], saved=vi["saved"], skipped=vi["skipped_blurry"]))

    cols = st.columns(len(CATS))
    for c, k in zip(cols, CATS):
        c.metric(_("cat_" + k), counts[k])

    df = pd.DataFrame(rows)
    st.subheader(_("table_title"))
    disp = pd.DataFrame({
        _("col_file"): df["file"],
        _("col_problem"): df["key"].map(lambda k: _("cat_" + k)),
        _("col_level"): df["level"].map(lambda v: _("lvl_" + v) if v else ""),
        _("col_pct"): df["problem_pct"],
        _("col_stress"): df["suvsizlik_pct"],
        _("col_dry"): df["quruq_tuproq_pct"],
        _("col_weed"): df["begona_ot_pct"],
        _("col_quality"): df["quality"].map(lambda v: _(v) if v else ""),
        **({_("ai_col"): df["ai_summary"].where(df["ai_error"] == "", "⚠ " + df["ai_error"])} if "ai_summary" in df else {}),
    })
    st.dataframe(disp, hide_index=True)
    st.download_button(_("csv_dl"), df.to_csv(index=False).encode("utf-8-sig"), "report.csv", "text/csv")

    # GPS xaritasi
    st.subheader(_("map_title"))
    pts = [r for r in rows if r.get("lat") is not None and r.get("lon") is not None]
    if pts:
        labels = {k: _(k) for k in ("map_sat", "map_hybrid", "map_relief", "map_plain", "map_path", "map_legend", "map_offline")}
        labels = {"sat": labels["map_sat"], "hybrid": labels["map_hybrid"], "relief": labels["map_relief"],
                  "plain": labels["map_plain"], "path": labels["map_path"], "legend": labels["map_legend"],
                  "offline": labels["map_offline"], **{"cat_" + k: _("cat_" + k) for k in CATS}}
        components.html(build_map_html(pts, run["out_dir"], labels), height=620)
        kml = Path(run["out_dir"]) / "problems.kml"
        if kml.exists():
            st.download_button(_("kml_dl"), kml.read_bytes(), "problems.kml", "application/vnd.google-earth.kml+xml")
        st.caption(_("map_note") + " " + _("map_credit"))
    else:
        st.caption(_("map_none"))

    st.subheader(_("sections_title"))
    tabs = st.tabs([f"{_('cat_' + k)} ({counts[k]})" for k in CATS])
    for tab, k in zip(tabs, CATS):
        with tab:
            items = [r for r in rows if r["key"] == k]
            if not items:
                st.caption(_("no_frames"))
                continue
            st.caption(_("advice", a=_("adv_" + k), f="2_sorted/" + CATS[k][0]))
            grid = st.columns(4)
            for i, r in enumerate(items[:24]):
                grid[i % 4].image(str(Path(run["out_dir"]) / r["saved_as"]), caption=r["file"])
            if len(items) > 24:
                st.caption(_("more", n=len(items) - 24))
            ai_items = [r for r in items if r.get("ai_summary")]
            if ai_items:
                with st.expander(_("ai_expander", n=len(ai_items))):
                    for r in ai_items:
                        st.markdown(f"**{r['file']}** · {_('ai_crop')}: {r['ai_crop'] or '?'} · "
                                    f"{r['ai_confidence']}\n\n{r['ai_summary']}"
                                    + (f"\n\n*{r['ai_issues']}*" if r["ai_issues"] else "")
                                    + (f"\n\n💡 {_('ai_advice')}: {r['ai_advice']}" if r["ai_advice"] else ""))


# ======================= 1) VIDEO =======================
if mode == "mode_video":
    st.caption(_("video_cap"))
    up = srt_up = None
    txt = ""
    if use_demo:
        st.info(_("video_demo"))
    else:
        up = st.file_uploader(_("video_upload"), type=["mp4", "mov", "avi", "mkv", "m4v"])
        srt_up = st.file_uploader(_("srt_upload"), type=["srt"])
        txt = st.text_input(_("video_path"), placeholder=r"D:\dron\uchish1.mp4")
    c1, c2, c3, c4 = st.columns(4)
    interval = c1.number_input(_("interval"), 0.2, 30.0, 2.0, 0.2)
    start_s = c2.number_input(_("skip_start"), 0.0, 3600.0, 0.0, 1.0)
    end_s = c3.number_input(_("skip_end"), 0.0, 3600.0, 0.0, 1.0)
    max_f = c4.number_input(_("max_frames"), 5, 2000, 150, 5)
    skip_blur = st.checkbox(_("skip_blur"), value=True)

    if st.button(_("start"), type="primary"):
        try:
            session = new_session("video")
            if use_demo:
                video_path = make_demo_video(session / "demo_video.mp4")
            elif up is not None:
                session.mkdir(parents=True, exist_ok=True)
                video_path = session / Path(up.name).name
                video_path.write_bytes(up.getbuffer())
                if srt_up is not None:
                    video_path.with_suffix(".srt").write_bytes(srt_up.getbuffer())
            elif txt.strip():
                video_path = Path(txt.strip().strip('"'))
                if not video_path.exists():
                    raise FileNotFoundError(_("err_not_found", p=video_path))
            else:
                raise ValueError(_("err_no_video"))
            bar = st.progress(0.0, text=_("progress_video"))
            res = scan_video(video_path, session, interval, start_s, end_s, int(max_f), skip_blur, th,
                             progress=lambda f: bar.progress(min(float(f), 1.0)), lang=lang, ai=ai_cfg)
            bar.empty()
            st.session_state["run"] = res
        except Exception as e:
            st.error(_("err", e=e))

# ======================= 2) RASMLAR PAPKASI =======================
elif mode == "mode_folder":
    st.caption(_("folder_cap"))
    folder_txt, ups = "", None
    if use_demo:
        st.info(_("folder_demo"))
    else:
        folder_txt = st.text_input(_("folder_path"), placeholder=r"D:\dron\uchish1_rasmlar")
        ups = st.file_uploader(_("folder_drop"), type=["jpg", "jpeg", "png", "tif", "tiff"],
                               accept_multiple_files=True)
    if st.button(_("start"), type="primary"):
        try:
            session = new_session("images")
            if use_demo:
                generate_problem_frames(session / "1_frames", n_each=2)
                paths = list_images(session / "1_frames")
            elif ups:
                d = session / "1_frames"
                d.mkdir(parents=True, exist_ok=True)
                paths = []
                for f in ups:
                    p = d / Path(f.name).name
                    p.write_bytes(f.getbuffer())
                    paths.append(p)
            elif folder_txt.strip():
                src = Path(folder_txt.strip().strip('"'))
                if not src.is_dir():
                    raise FileNotFoundError(_("err_not_found", p=src))
                paths = list_images(src)
            else:
                raise ValueError(_("err_no_folder"))
            if not paths:
                raise ValueError(_("err_no_images"))
            bar = st.progress(0.0, text=_("progress_scan"))
            res = scan_frames(paths, session, th, progress=lambda f: bar.progress(min(float(f), 1.0)), lang=lang, ai=ai_cfg)
            bar.empty()
            st.session_state["run"] = res
        except Exception as e:
            st.error(_("err", e=e))

# ======================= 3) t1 / t2 =======================
else:
    st.caption(_("pair_cap"))
    pairs = {}
    if use_demo:
        with tempfile.TemporaryDirectory() as tmp:
            t1, t2 = Path(tmp) / "t1", Path(tmp) / "t2"
            generate_samples(t1, t2, n=6, seed=42)
            pairs = {p.stem: (p.read_bytes(), (t2 / p.name).read_bytes()) for p in sorted(t1.glob("*.png"))}
    else:
        c1, c2 = st.columns(2)
        f1 = c1.file_uploader(_("pair_t1"), type=["png", "jpg", "jpeg", "tif", "tiff"], accept_multiple_files=True)
        f2 = c2.file_uploader(_("pair_t2"), type=["png", "jpg", "jpeg", "tif", "tiff"], accept_multiple_files=True)
        d1 = {Path(f.name).stem: f.getvalue() for f in f1 or []}
        d2 = {Path(f.name).stem: f.getvalue() for f in f2 or []}
        for k in sorted(set(d1) & set(d2)):
            pairs[k] = (d1[k], d2[k])
        for k in sorted(set(d1) ^ set(d2)):
            st.warning(_("pair_missing", k=k))
    if not pairs:
        st.info(_("pair_hint"))
        st.stop()

    dec = lambda b: cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    cfg = Config(exg_drop_thr=drop, min_blob_area=min_area, changed_min_percent=min_pct)
    with st.spinner(_("progress_scan")):
        results = [analyze_pair(n, dec(b1), dec(b2), cfg) for n, (b1, b2) in pairs.items()]
    m1, m2 = st.columns(2)
    m1.metric(_("total_pairs"), len(results))
    m2.metric(_("changed_pairs"), sum(r.changed for r in results))
    df = pd.DataFrame([{_("col_name"): r.name, _("col_state"): _("st_changed") if r.changed else _("st_normal"),
                        _("col_damaged"): r.damaged_percent, _("col_level"): _("lvl_" + r.severity),
                        _("col_hotspots"): r.hotspot_count} for r in results]).sort_values(_("col_damaged"), ascending=False)
    st.dataframe(df, hide_index=True)
    st.download_button(_("csv_dl"), df.to_csv(index=False).encode("utf-8-sig"), "report.csv", "text/csv")
    rgb = lambda x: cv2.cvtColor(x, cv2.COLOR_BGR2RGB)
    for r in sorted(results, key=lambda r: -r.damaged_percent):
        with st.expander(f"{'⚠️' if r.changed else '✅'} {r.name} — {r.damaged_percent:.2f}% ({_('lvl_' + r.severity)})",
                         expanded=r.changed):
            a, b, c = st.columns(3)
            a.image(rgb(r.img1), caption="t1")
            b.image(rgb(r.img2_aligned), caption="t2")
            c.image(rgb(overlay(r)))
            for lvl, key, params in r.notes:
                {"ok": st.success, "info": st.info, "warn": st.warning, "error": st.error}[lvl](_(key, **params))

# ---------------- Natijalar (1 va 2-rejim) ----------------
if mode != "mode_pair" and "run" in st.session_state:
    st.divider()
    show_scan_results(st.session_state["run"])

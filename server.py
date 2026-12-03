"""AgroSky AI - server kirish nuqtasi (Render, Railway, Docker, VPS).

Bitta buyruq hammasini ishga tushiradi:
  1) Streamlit veb-ilova ($PORT portida)
  2) Keep-alive: server o'zini har 10 daqiqada ochiq manzil orqali "uyg'otib" turadi
     (bepul tariflarda 15 daqiqa so'rov bo'lmasa server uxlab qoladi)
  3) Telegram bot (TELEGRAM_BOT_TOKEN berilgan bo'lsa)

Muhit o'zgaruvchilari: PORT, KEEPALIVE_URL (yoki Render'da RENDER_EXTERNAL_URL avtomatik),
KEEPALIVE_SECONDS (standart 600), TELEGRAM_BOT_TOKEN, ALLOWED_USERS, APP_PASSWORD.
"""
import logging
import os
import random
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
log = logging.getLogger("agrosky.server")


def public_url():
    url = os.environ.get("KEEPALIVE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or ""
    if not url and os.environ.get("RAILWAY_PUBLIC_DOMAIN"):
        url = "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"]
    return url.rstrip("/")


def ping_once(url, session=None):
    """Ochiq manzilga so'rov yuboradi. True = javob keldi."""
    try:
        r = (session or requests).get(f"{url}/_stcore/health", timeout=30)
        return r.status_code < 500
    except requests.RequestException as e:
        log.warning("keep-alive xatosi: %s", e)
        return False


def keepalive_loop(url, every, stop):
    log.info("Keep-alive yoqildi: %s har ~%d s", url, every)
    stop.wait(60)  # avval Streamlit ishga tushib olsin
    while not stop.is_set():
        ok = ping_once(url)
        log.info("keep-alive ping: %s", "ok" if ok else "javob yo'q")
        stop.wait(every + random.uniform(-30, 30))


def start_streamlit(port):
    cmd = [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
           f"--server.port={port}", "--server.address=0.0.0.0", "--server.headless=true",
           "--browser.gatherUsageStats=false", "--global.developmentMode=false"]
    return subprocess.Popen(cmd, cwd=ROOT)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    port = int(os.environ.get("PORT", "8501"))
    stop = threading.Event()

    url = public_url()
    if url:
        every = max(120, min(int(os.environ.get("KEEPALIVE_SECONDS", "600")), 840))
        threading.Thread(target=keepalive_loop, args=(url, every, stop), daemon=True, name="keepalive").start()
    else:
        log.warning("KEEPALIVE_URL/RENDER_EXTERNAL_URL yo'q: o'zini-o'zi ping o'chirilgan. "
                    "Tashqi ping (UptimeRobot / GitHub Actions) ishlatish tavsiya etiladi.")

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if token:
        from bot.main import run_with_restart
        threading.Thread(target=run_with_restart, args=(token,), daemon=True, name="telegram-bot").start()
    else:
        log.info("TELEGRAM_BOT_TOKEN berilmagan: bot ishga tushmaydi.")

    proc = start_streamlit(port)

    def shutdown(*_):
        stop.set()
        if proc.poll() is None:
            proc.terminate()
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    fails = 0
    while True:  # Streamlit yiqilsa qayta ishga tushiramiz
        code = proc.wait()
        fails += 1
        log.error("Streamlit to'xtadi (kod %s), qayta ishga tushirilmoqda (%d)", code, fails)
        time.sleep(min(5 * fails, 30))
        proc = start_streamlit(port)


if __name__ == "__main__":
    main()

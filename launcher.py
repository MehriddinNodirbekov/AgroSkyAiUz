"""AgroSky AI - exe uchun ishga tushirgich: Streamlit serverini ishga tushiradi va brauzerni ochadi.
  AgroSky.exe          - faqat shu kompyuterda
  AgroSky.exe --lan    - telefon/planshetdan ham (bir xil Wi-Fi)"""
import os
import sys
import threading
import webbrowser
from pathlib import Path

PORT = 8501


def main():
    frozen = getattr(sys, "frozen", False)
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    if frozen:  # natijalar Program Files ga emas, foydalanuvchi papkasiga yoziladi
        os.environ.setdefault("CROP_MONITOR_HOME", str(Path.home() / "AgroSkyAI"))
    lan = "--lan" in sys.argv
    if lan:
        os.environ["CROP_LAN"] = "1"
    sys.path.insert(0, str(base))
    os.chdir(base)
    threading.Timer(4.0, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", str(base / "app.py"), f"--server.port={PORT}", "--server.headless=true",
                "--browser.gatherUsageStats=false", "--global.developmentMode=false",
                f"--server.address={'0.0.0.0' if lan else 'localhost'}"]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()

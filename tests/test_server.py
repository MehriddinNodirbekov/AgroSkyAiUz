"""Keep-alive sinovi: mahalliy HTTP server bilan."""
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server  # noqa: E402

HITS = []


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path)
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

    def log_message(self, *a): pass


def test_ping():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    assert server.ping_once(url) is True
    assert HITS == ["/_stcore/health"]
    assert server.ping_once("http://127.0.0.1:1") is False
    srv.shutdown()


def test_public_url(monkeypatch=None):
    import os
    os.environ.pop("KEEPALIVE_URL", None)
    os.environ["RENDER_EXTERNAL_URL"] = "https://x.onrender.com/"
    assert server.public_url() == "https://x.onrender.com"


if __name__ == "__main__":
    test_ping(); test_public_url(); print("OK: server sinovlari o'tdi")

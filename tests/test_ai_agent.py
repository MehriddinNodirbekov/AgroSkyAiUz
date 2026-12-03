"""AI agent sinovi (internet va API kalit kerak emas): lokal soxta server Anthropic va OpenAI formatlarini taqlid qiladi.
Ishga tushirish: python tests/test_ai_agent.py"""
import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.ai_agent import AISettings, analyze_image, parse_reply, test_connection
from src.field_scan import list_images, scan_frames
from src.synthetic import generate_problem_frames

REPLY = {"primary": "begona_ot", "confidence": 0.9, "crop": "bug'doy", "growth_stage": "boshoqlash",
         "issues": [{"name": "begona o't", "severity": "mid", "evidence": "o'ng burchakda och yashil dog'lar"}],
         "summary": "Dalada begona o't dog'lari bor.", "advice": "Gerbitsid sepishni rejalashtiring."}
SEEN = []


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append((self.path, {k.lower(): v for k, v in self.headers.items()}, body))
        text = "Mana javob:\n```json\n" + json.dumps(REPLY) + "\n```"
        if self.path.endswith("/messages"):
            out = {"content": [{"type": "text", "text": text}]}
        elif self.path.endswith("/chat/completions"):
            out = {"choices": [{"message": {"content": text}}]}
        else:
            self.send_error(404)
            return
        raw = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


def _server():
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def test_parse():
    r = parse_reply("blah " + json.dumps({**REPLY, "primary": "xato", "confidence": 5}) + " tail")
    assert r["primary"] is None and r["confidence"] == 1.0
    try:
        parse_reply("json yo'q")
        assert False
    except ValueError:
        pass


def test_providers_and_pipeline():
    srv, url = _server()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        generate_problem_frames(tmp / "in", n_each=1)
        paths = list_images(tmp / "in")
        import cv2
        img = cv2.imread(str(paths[0]))

        # Anthropic formati
        a = AISettings(enabled=True, provider="anthropic", base_url=url, api_key="k-test", model="m1")
        r = analyze_image(img, a, {"primary": "x"}, "uz")
        assert r["primary"] == "begona_ot" and r["crop"] == "bug'doy", r
        path, headers, body = SEEN[-1]
        assert path == "/v1/messages" and headers["x-api-key"] == "k-test" and headers["anthropic-version"]
        assert body["messages"][0]["content"][0]["source"]["media_type"] == "image/jpeg"

        # OpenAI-mos format (o'z IP/URL), kalitsiz ham ishlashi kerak (lokal server)
        o = AISettings(enabled=True, provider="openai", base_url=url + "/v1", model="m2")
        assert o.ready()
        r = analyze_image(img, o, None, "en")
        assert r["primary"] == "begona_ot"
        path, headers, body = SEEN[-1]
        assert path == "/v1/chat/completions" and "authorization" not in headers
        assert body["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
        assert test_connection(o)[0]

        # pipeline: override + max_frames chegarasi + hisobot
        n_before = len(SEEN)
        o.scope, o.override, o.max_frames = "all", True, 2
        res = scan_frames(paths, tmp / "out", ai=o)
        assert res["ai_stats"]["used"] == 2 and len(SEEN) - n_before == 2, res["ai_stats"]
        assert all(set(r) >= {"ai_summary", "ai_error"} for r in res["rows"])  # CSV ustunlari bir xil
        assert any(r["key"] == "begona_ot" and r["ai_summary"] for r in res["rows"])
        assert "Gerbitsid" in (tmp / "out" / "report.txt").read_text(encoding="utf-8")

        # AI o'chiq bo'lsa tarmoqqa chiqmaydi
        n_before = len(SEEN)
        scan_frames(paths, tmp / "out2", ai=AISettings(enabled=False, base_url=url))
        assert len(SEEN) == n_before
    srv.shutdown()


def test_error_does_not_break_scan():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        generate_problem_frames(tmp / "in", n_each=1)
        bad = AISettings(enabled=True, provider="openai", base_url="http://127.0.0.1:9/v1", scope="all", max_frames=1,
                         timeout=2)
        res = scan_frames(list_images(tmp / "in"), tmp / "out", ai=bad)
        assert res["ai_stats"]["errors"] == 1 and len(res["rows"]) > 1
        assert any(r["ai_error"] for r in res["rows"])


if __name__ == "__main__":
    test_parse()
    test_providers_and_pipeline()
    test_error_does_not_break_scan()
    print("OK: ai_agent")

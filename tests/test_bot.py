"""Bot sinovi: haqiqiy Telegramsiz, soxta mijoz bilan.  python tests/test_bot.py  (yoki: pytest)"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot.main import Bot  # noqa: E402
from bot.tgapi import TgError  # noqa: E402
from src.synthetic import generate_problem_frames, generate_samples, make_demo_video  # noqa: E402


class FakeTG:
    def __init__(self):
        self.log, self.files, self.n = [], {}, 100

    def _m(self, kind, **kw):
        self.n += 1
        self.log.append((kind, kw))
        return {"message_id": self.n}

    def send(self, cid, text, kb=None, **kw): return self._m("send", text=text, kb=kb)
    def edit(self, cid, mid, text, kb=None): return self._m("edit", text=text, kb=kb)
    def delete(self, cid, mid): self.log.append(("delete", {}))
    def photo(self, cid, b, caption=None, kb=None): return self._m("photo", caption=caption, kb=kb, size=len(b))
    def document(self, cid, name, b, caption=None, kb=None): return self._m("doc", name=name, kb=kb)
    def album(self, cid, items): return self._m("album", n=len(items))
    def answer(self, *a, **k): pass
    def typing(self, *a, **k): pass
    def get_file_info(self, fid):
        if fid not in self.files:
            raise TgError(400, "Bad Request: file is too big")
        return {"file_path": fid}
    def download(self, path, max_bytes=None): return self.files[path]
    def setup(self, c): pass

    def kinds(self): return [k for k, _ in self.log]
    def last(self, kind): return [kw for k, kw in self.log if k == kind][-1]


def mk(tmp):
    tg = FakeTG()
    return Bot(tg=tg, allowed=[], data_dir=tmp, sync=True), tg


def msg(**kw):
    return {"message": {"chat": {"id": 1}, "from": {"id": 1, "language_code": "uz"}, **kw}}


def test_menu_and_settings():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mk(tmp)
        bot.handle(msg(text="/start"))
        assert "AgroSky" in tg.last("send")["text"] and tg.last("send")["kb"]
        bot.handle({"callback_query": {"id": "1", "data": "l:ru", "from": {"id": 1},
                                       "message": {"chat": {"id": 1}, "message_id": 5}}})
        assert "Мониторинг" in tg.last("edit")["text"]
        bot.handle({"callback_query": {"id": "1", "data": "s:sens", "from": {"id": 1},
                                       "message": {"chat": {"id": 1}, "message_id": 5}}})
        assert bot.st(1)["preset"] == "sens"
        assert (Path(tmp) / "bot_users.json").exists()


def test_web_button():
    import os
    os.environ["WEB_URL"] = "https://agrosky.onrender.com"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            bot, tg = mk(tmp)
            bot.handle(msg(text="/start"))
            btns = [b for row in tg.last("send")["kb"]["inline_keyboard"] for b in row]
            assert any(b.get("url") == "https://agrosky.onrender.com" for b in btns)
            bot.handle(msg(text="/web"))
            assert tg.last("send")["kb"]["inline_keyboard"][0][0]["url"].startswith("https://")
    finally:
        os.environ.pop("WEB_URL", None)


def test_photo_flow():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mk(tmp)
        frames = generate_problem_frames(Path(tmp) / "f", n_each=1, seed=2)
        for name, truth in frames.items():
            tg.files[name] = (Path(tmp) / "f" / name).read_bytes()
            tg.log.clear()
            bot.handle(msg(photo=[{"file_id": name, "file_size": 1000}]))
            cap = tg.last("photo")["caption"]
            assert "Tahlil natijasi" in cap and len(cap) <= 1024, (truth, len(cap))
            assert "delete" in tg.kinds()
        # kattalashtirilgan rasm: GPS bilan fayl sifatida
        n = next(iter(frames))
        tg.log.clear()
        bot.handle(msg(document={"file_id": n, "mime_type": "image/jpeg", "file_name": n}))
        assert "maps.google.com" in tg.last("photo")["caption"]


def test_bad_and_big():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mk(tmp)
        tg.files["x"] = b"not an image"
        bot.handle(msg(photo=[{"file_id": "x"}]))
        assert "o'qib bo'lmadi" in tg.last("send")["text"]
        tg.log.clear()
        bot.handle(msg(video={"file_id": "big", "file_size": 50 * 1024 * 1024}))
        assert "20 MB" in tg.last("edit")["text"]
        assert bot.st(1)["busy"] is False


def test_compare_flow():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mk(tmp)
        truth = generate_samples(Path(tmp) / "t1", Path(tmp) / "t2", n=2, seed=7)
        name = sorted(truth)[0]
        for tag in ("t1", "t2"):
            tg.files[tag] = next((Path(tmp) / tag).glob(name + ".*")).read_bytes()
        bot.handle(msg(text="/compare"))
        bot.handle(msg(photo=[{"file_id": "t1"}]))
        assert "2/2" in tg.last("send")["text"]
        tg.log.clear()
        bot.handle(msg(photo=[{"file_id": "t2"}]))
        assert "solishtirildi" in tg.last("photo")["caption"]
        assert bot.st(1)["mode"] is None


def test_video_flow():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mk(tmp)
        bot.max_frames = 8
        v = make_demo_video(Path(tmp) / "v.mp4", seconds=16, fps=10)
        tg.files["v"] = Path(v).read_bytes()
        bot.handle(msg(video={"file_id": "v", "file_size": 1000}))
        assert "Video tahlili tayyor" in tg.last("edit")["text"]
        names = [kw["name"] for k, kw in tg.log if k == "doc"]
        assert "report.csv" in names
        assert "album" in tg.kinds() or "photo" in tg.kinds()
        assert tg.log[-1][1]["kb"], "oxirgi xabarda tugmalar bo'lishi kerak"


def test_access_control():
    with tempfile.TemporaryDirectory() as tmp:
        tg = FakeTG()
        bot = Bot(tg=tg, allowed=[42], data_dir=tmp, sync=True)
        bot.handle(msg(text="/start"))
        assert "yopiq" in tg.last("send")["text"]
        bot.handle(msg(text="/id"))
        assert "<code>1</code>" in tg.last("send")["text"]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
    print("OK: bot sinovlari o'tdi")

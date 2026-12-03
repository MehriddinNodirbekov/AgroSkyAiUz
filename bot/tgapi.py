"""Telegram Bot API uchun yengil mijoz (requests asosida)."""
import json
import logging
import time

import requests

log = logging.getLogger("agrosky.tg")


class TgError(RuntimeError):
    def __init__(self, code, desc):
        super().__init__(f"Telegram {code}: {desc}")
        self.code, self.desc = code, desc


class Telegram:
    def __init__(self, token, base="https://api.telegram.org", session=None):
        self.token = token
        self.url = f"{base}/bot{token}"
        self.file_url = f"{base}/file/bot{token}"
        self.s = session or requests.Session()

    # ---------- past daraja ----------
    def call(self, method, params=None, files=None, timeout=30, retries=3):
        data = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                for k, v in (params or {}).items() if v is not None}
        for attempt in range(retries):
            try:
                r = self.s.post(f"{self.url}/{method}", data=data, files=files, timeout=timeout)
            except requests.RequestException as e:
                if attempt == retries - 1:
                    raise
                log.warning("%s tarmoq xatosi: %s (qayta urinish)", method, e)
                time.sleep(1.5 * (attempt + 1))
                continue
            try:
                j = r.json()
            except ValueError:
                raise TgError(r.status_code, r.text[:200])
            if j.get("ok"):
                return j["result"]
            code, desc = j.get("error_code", r.status_code), j.get("description", "")
            if code == 429 and attempt < retries - 1:
                time.sleep(min(int(j.get("parameters", {}).get("retry_after", 2)), 30) + 0.5)
                continue
            raise TgError(code, desc)

    # ---------- xabarlar ----------
    def send(self, chat_id, text, kb=None, **kw):
        return self.call("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                                         "disable_web_page_preview": True, "reply_markup": kb, **kw})

    def edit(self, chat_id, message_id, text, kb=None):
        try:
            return self.call("editMessageText", {"chat_id": chat_id, "message_id": message_id, "text": text,
                                                 "parse_mode": "HTML", "disable_web_page_preview": True,
                                                 "reply_markup": kb})
        except TgError as e:
            if "not modified" in e.desc:
                return None
            raise

    def delete(self, chat_id, message_id):
        try:
            self.call("deleteMessage", {"chat_id": chat_id, "message_id": message_id})
        except Exception:
            pass

    def photo(self, chat_id, jpg_bytes, caption=None, kb=None):
        return self.call("sendPhoto", {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML",
                                       "reply_markup": kb},
                         files={"photo": ("result.jpg", jpg_bytes, "image/jpeg")}, timeout=90)

    def document(self, chat_id, name, data, caption=None, kb=None):
        return self.call("sendDocument", {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML",
                                          "reply_markup": kb},
                         files={"document": (name, data)}, timeout=90)

    def album(self, chat_id, items):
        """items: [(jpg_bytes, caption_or_None), ...] (2..10 ta)"""
        media, files = [], {}
        for i, (data, cap) in enumerate(items):
            media.append({"type": "photo", "media": f"attach://p{i}",
                          **({"caption": cap, "parse_mode": "HTML"} if cap else {})})
            files[f"p{i}"] = (f"p{i}.jpg", data, "image/jpeg")
        return self.call("sendMediaGroup", {"chat_id": chat_id, "media": media}, files=files, timeout=120)

    def answer(self, cb_id, text=None, alert=False):
        try:
            self.call("answerCallbackQuery", {"callback_query_id": cb_id, "text": text, "show_alert": alert})
        except Exception:
            pass

    def typing(self, chat_id, action="typing"):
        try:
            self.call("sendChatAction", {"chat_id": chat_id, "action": action}, retries=1)
        except Exception:
            pass

    # ---------- fayllar ----------
    def get_file_info(self, file_id):
        return self.call("getFile", {"file_id": file_id})

    def download(self, file_path, max_bytes=None):
        r = self.s.get(f"{self.file_url}/{file_path}", timeout=120, stream=True)
        r.raise_for_status()
        buf = bytearray()
        for chunk in r.iter_content(256 * 1024):
            buf += chunk
            if max_bytes and len(buf) > max_bytes:
                raise TgError(413, "file too large")
        return bytes(buf)

    # ---------- yangilanishlar ----------
    def updates(self, offset=None, timeout=50):
        return self.call("getUpdates", {"offset": offset, "timeout": timeout,
                                        "allowed_updates": ["message", "callback_query"]},
                         timeout=timeout + 15, retries=1)

    def setup(self, commands_by_lang):
        """commands_by_lang: {None|'ru'|'en': [(cmd, desc), ...]}"""
        try:
            self.call("deleteWebhook", {"drop_pending_updates": False})
        except Exception as e:
            log.warning("deleteWebhook: %s", e)
        for lang, cmds in commands_by_lang.items():
            try:
                self.call("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in cmds],
                                            "language_code": lang})
            except Exception as e:
                log.warning("setMyCommands(%s): %s", lang, e)


def kb(rows):
    """rows: [[(text, callback_data), ...], ...] -> inline_keyboard"""
    def btn(t, d):
        return {"text": t, "url": d} if d.startswith("https://") else {"text": t, "callback_data": d}
    return {"inline_keyboard": [[btn(t, d) for t, d in row] for row in rows]}

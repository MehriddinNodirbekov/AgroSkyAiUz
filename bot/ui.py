"""Bot matnlari (uz/ru/en), xabar kartalari va tugmalar. Telegram HTML formatida."""
import os
from html import escape

from src.i18n import tr
from src.problems import PROBLEM_KEYS
from .tgapi import kb

LANGS = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}
ICON = {"suvsizlik": "💧", "quruq_tuproq": "🏜", "begona_ot": "🌿", "muammosiz": "✅", "sifatsiz": "📵"}
LEVEL = {"low": "🟡", "mid": "🟠", "high": "🔴", "": "🟢"}
SEV = {"none": "🟢", "low": "🟡", "mid": "🟠", "high": "🔴"}


def _s(uz, ru, en):
    return {"uz": uz, "ru": ru, "en": en}


T = {
    "welcome": _s(
        "🌾 <b>AgroSky AI</b>\n<i>Dron va sun'iy intellekt bilan ekin monitoringi</i>\n\n"
        "Dala suratini yoki dron videosini yuboring, men quyidagilarni aniqlayman:\n"
        "💧 suv yetishmasligi\n🏜 ochiq quruq tuproq\n🌿 begona o't\n\n"
        "Pastdagi tugmalardan birini tanlang yoki to'g'ridan-to'g'ri rasm yuboring 👇",
        "🌾 <b>AgroSky AI</b>\n<i>Мониторинг посевов с помощью дронов и ИИ</i>\n\n"
        "Отправьте фото поля или видео с дрона, и я найду:\n"
        "💧 нехватку воды\n🏜 сухую открытую почву\n🌿 сорняки\n\n"
        "Выберите кнопку ниже или просто отправьте фото 👇",
        "🌾 <b>AgroSky AI</b>\n<i>Crop monitoring with drones and AI</i>\n\n"
        "Send a field photo or drone video and I will detect:\n"
        "💧 water stress\n🏜 dry bare soil\n🌿 weeds\n\n"
        "Pick a button below or just send a photo 👇"),
    "help": _s(
        "ℹ️ <b>Qanday ishlaydi</b>\n\n"
        "📷 <b>Rasm</b>: rasm yuboring, natija 5-10 soniyada keladi.\n"
        "🎥 <b>Video</b>: kadrlarga bo'linadi, har biri tahlil qilinadi, hisobot (CSV, KML) yuboriladi.\n"
        "🔁 <b>Solishtirish</b>: bir dalaning ikki sanadagi rasmi, ekin qayerda zararlangani ko'rsatiladi.\n\n"
        "💡 <b>Maslahat</b>\n"
        "• Telegram rasmni siqadi. Aniqroq natija va GPS uchun rasmni <b>«Fayl» sifatida</b> yuboring.\n"
        "• Telegram botlar 20 MB dan katta faylni ololmaydi. Katta video uchun veb-ilovadan foydalaning.\n"
        "• Natijalar rang va shaklga asoslangan <b>taxminiy baho</b>. Dalada tekshirib ko'ring.",
        "ℹ️ <b>Как это работает</b>\n\n"
        "📷 <b>Фото</b>: отправьте снимок, результат придёт за 5-10 секунд.\n"
        "🎥 <b>Видео</b>: делится на кадры, каждый анализируется, приходит отчёт (CSV, KML).\n"
        "🔁 <b>Сравнение</b>: два снимка поля с разных дат, видно где посевы пострадали.\n\n"
        "💡 <b>Советы</b>\n"
        "• Telegram сжимает фото. Для точности и GPS отправляйте <b>как файл</b>.\n"
        "• Боты не принимают файлы больше 20 МБ. Для больших видео используйте веб-приложение.\n"
        "• Результаты это <b>приблизительная оценка</b> по цвету и форме. Проверьте в поле.",
        "ℹ️ <b>How it works</b>\n\n"
        "📷 <b>Photo</b>: send a picture, the result arrives in 5-10 seconds.\n"
        "🎥 <b>Video</b>: split into frames, each one analysed, report (CSV, KML) sent back.\n"
        "🔁 <b>Compare</b>: two photos of one field from different dates show where the crop got damaged.\n\n"
        "💡 <b>Tips</b>\n"
        "• Telegram compresses photos. For best accuracy and GPS send the picture <b>as a file</b>.\n"
        "• Bots cannot receive files over 20 MB. Use the web app for large videos.\n"
        "• Results are an <b>estimate</b> based on colour and shape. Verify in the field."),
    "btn_photo": _s("📷 Rasm tahlili", "📷 Анализ фото", "📷 Photo analysis"),
    "btn_video": _s("🎥 Video tahlili", "🎥 Анализ видео", "🎥 Video analysis"),
    "btn_cmp": _s("🔁 Ikki sanani solishtirish", "🔁 Сравнить две даты", "🔁 Compare two dates"),
    "btn_set": _s("⚙️ Sezgirlik", "⚙️ Чувствительность", "⚙️ Sensitivity"),
    "btn_lang": _s("🌐 Til", "🌐 Язык", "🌐 Language"),
    "btn_help": _s("ℹ️ Yordam", "ℹ️ Помощь", "ℹ️ Help"),
    "btn_web": _s("🌐 Veb-ilova", "🌐 Веб-приложение", "🌐 Web app"),
    "web_msg": _s("🌐 <b>Veb-ilova</b>\nKatta videolar, GPS xarita va batafsil sozlamalar uchun to'liq versiya.",
                  "🌐 <b>Веб-приложение</b>\nПолная версия: большие видео, карта GPS и подробные настройки.",
                  "🌐 <b>Web app</b>\nThe full version: large videos, GPS map and detailed settings."),
    "web_none": _s("Veb-ilova manzili sozlanmagan.", "Адрес веб-приложения не настроен.", "The web app URL is not configured."),
    "btn_menu": _s("🏠 Menyu", "🏠 Меню", "🏠 Menu"),
    "btn_more_photo": _s("📷 Yana rasm", "📷 Ещё фото", "📷 Another photo"),
    "btn_cancel": _s("✖️ Bekor qilish", "✖️ Отмена", "✖️ Cancel"),
    "ask_photo": _s("📷 <b>Rasm yuboring</b>\nAniqroq natija uchun «Fayl» sifatida yuboring.",
                    "📷 <b>Отправьте фото</b>\nДля точности отправляйте «как файл».",
                    "📷 <b>Send a photo</b>\nFor best accuracy send it as a file."),
    "ask_video": _s("🎥 <b>Dron videosini yuboring</b>\nHajmi 20 MB gacha. Har {n} soniyadan bitta kadr olinadi (eng ko'pi {m} ta).",
                    "🎥 <b>Отправьте видео с дрона</b>\nДо 20 МБ. Берётся один кадр каждые {n} с (максимум {m}).",
                    "🎥 <b>Send a drone video</b>\nUp to 20 MB. One frame every {n} s is taken (max {m})."),
    "cmp_1": _s("🔁 <b>1/2</b>  Avval olingan (eski) rasmni yuboring.", "🔁 <b>1/2</b>  Отправьте ранний (старый) снимок.",
                "🔁 <b>1/2</b>  Send the earlier (older) photo."),
    "cmp_2": _s("✅ Qabul qilindi.\n🔁 <b>2/2</b>  Endi keyingi (yangi) rasmni yuboring. Xuddi shu dala va bir xil balandlik bo'lsa yaxshi.",
                "✅ Принято.\n🔁 <b>2/2</b>  Теперь отправьте новый снимок того же поля, желательно с той же высоты.",
                "✅ Got it.\n🔁 <b>2/2</b>  Now send the newer photo of the same field, ideally from the same height."),
    "working": _s("🔬 Tahlil qilinmoqda…", "🔬 Анализирую…", "🔬 Analysing…"),
    "downloading": _s("⬇️ Yuklab olinmoqda…", "⬇️ Загружаю…", "⬇️ Downloading…"),
    "video_progress": _s("🎞 <b>Video tahlil qilinmoqda</b>", "🎞 <b>Анализ видео</b>", "🎞 <b>Analysing video</b>"),
    "too_big": _s("⚠️ Fayl 20 MB dan katta, Telegram bot uni ola olmaydi. Videoni qisqartiring yoki veb-ilovadan foydalaning.",
                  "⚠️ Файл больше 20 МБ, бот не может его получить. Сократите видео или используйте веб-приложение.",
                  "⚠️ The file is over 20 MB and the bot cannot receive it. Trim the video or use the web app."),
    "bad_image": _s("⚠️ Rasmni o'qib bo'lmadi. JPG yoki PNG yuboring.", "⚠️ Не удалось прочитать изображение. Отправьте JPG или PNG.",
                    "⚠️ Could not read the image. Please send a JPG or PNG."),
    "busy": _s("⏳ Oldingi so'rovingiz hali tugamadi. Biroz kuting.", "⏳ Предыдущий запрос ещё выполняется. Подождите.",
               "⏳ Your previous request is still running. Please wait."),
    "queue_full": _s("🚦 Server band, bir ozdan keyin urinib ko'ring.", "🚦 Сервер занят, попробуйте чуть позже.",
                     "🚦 The server is busy, please try again shortly."),
    "fail": _s("😕 Xatolik yuz berdi: {e}", "😕 Произошла ошибка: {e}", "😕 Something went wrong: {e}"),
    "denied": _s("🔒 Bu bot yopiq. Kirish uchun administratorga murojaat qiling.\nSizning ID: <code>{id}</code>",
                 "🔒 Бот закрытый. Обратитесь к администратору.\nВаш ID: <code>{id}</code>",
                 "🔒 This bot is private. Contact the administrator.\nYour ID: <code>{id}</code>"),
    "unknown": _s("🤔 Rasm yoki video yuboring, yoki /start ni bosing.", "🤔 Отправьте фото или видео либо нажмите /start.",
                  "🤔 Send a photo or video, or press /start."),
    "set_title": _s("⚙️ <b>Sezgirlik</b>\nMuammo qanchalik kichik bo'lsa ham xabar berilsinmi?",
                    "⚙️ <b>Чувствительность</b>\nНасколько мелкие проблемы показывать?",
                    "⚙️ <b>Sensitivity</b>\nHow small a problem should be reported?"),
    "p_sens": _s("🔎 Sezgir", "🔎 Высокая", "🔎 High"),
    "p_std": _s("⚖️ Standart", "⚖️ Стандарт", "⚖️ Standard"),
    "p_tough": _s("🛡 Bardoshli", "🛡 Низкая", "🛡 Low"),
    "p_sens_d": _s("kichik muammolarni ham ushlaydi", "ловит даже небольшие проблемы", "catches even small problems"),
    "p_std_d": _s("tavsiya etiladi", "рекомендуется", "recommended"),
    "p_tough_d": _s("faqat aniq muammolar", "только явные проблемы", "only clear problems"),
    "set_saved": _s("Saqlandi ✅", "Сохранено ✅", "Saved ✅"),
    "lang_title": _s("🌐 Tilni tanlang", "🌐 Выберите язык", "🌐 Choose language"),
    # --- natija kartalari ---
    "res_title": _s("📊 <b>Tahlil natijasi</b>", "📊 <b>Результат анализа</b>", "📊 <b>Analysis result</b>"),
    "level": _s("Daraja", "Уровень", "Level"),
    "green": _s("Yashil qoplama", "Зелёное покрытие", "Green cover"),
    "advice": _s("Tavsiya", "Рекомендация", "Advice"),
    "legend": _s("⚠️ chegaradan oshgan · ✅ me'yorda", "⚠️ выше порога · ✅ в норме", "⚠️ above threshold · ✅ normal"),
    "row_suvsizlik": _s("Suv yetishmasligi", "Нехватка воды", "Water stress"),
    "row_quruq_tuproq": _s("Quruq tuproq", "Сухая почва", "Dry soil"),
    "row_begona_ot": _s("Begona o't", "Сорняки", "Weeds"),
    "gps": _s("📍 Joylashuv", "📍 Координаты", "📍 Location"),
    "pair_title": _s("🔁 <b>Ikki sana solishtirildi</b>", "🔁 <b>Сравнение двух дат</b>", "🔁 <b>Two-date comparison</b>"),
    "pair_changed": _s("Zararlangan joylar topildi", "Найдены повреждённые участки", "Damaged areas found"),
    "pair_same": _s("Sezilarli o'zgarish yo'q", "Существенных изменений нет", "No significant change"),
    "pair_dmg": _s("Zararlangan ekin", "Повреждено посевов", "Damaged crop"),
    "pair_growth": _s("Yangi o'sgan joy", "Новый рост", "New growth"),
    "pair_spots": _s("O'choqlar", "Очагов", "Hotspots"),
    "pair_sev": _s("Jiddiylik", "Серьёзность", "Severity"),
    "pair_panel": _s("Chapdan o'ngga: eski · yangi (moslangan) · ExG pasayishi · natija",
                     "Слева направо: старый · новый (совмещён) · падение ExG · результат",
                     "Left to right: old · new (aligned) · ExG drop · result"),
    "vid_title": _s("🎥 <b>Video tahlili tayyor</b>", "🎥 <b>Анализ видео завершён</b>", "🎥 <b>Video analysis complete</b>"),
    "vid_frames": _s("Tahlil qilingan kadrlar", "Проанализировано кадров", "Frames analysed"),
    "vid_dur": _s("Davomiyligi", "Длительность", "Duration"),
    "vid_worst": _s("Eng muammoli kadrlar", "Самые проблемные кадры", "Most problematic frames"),
    "vid_files": _s("📎 Hisobot: CSV jadval, KML xarita (Google Earth), matnli xulosa",
                    "📎 Отчёт: таблица CSV, карта KML (Google Earth), текстовая сводка",
                    "📎 Report: CSV table, KML map (Google Earth), text summary"),
    "vid_nogps": _s("ℹ️ GPS topilmadi. Xarita uchun dron videosi bilan birga .srt faylini veb-ilovada yuklang.",
                    "ℹ️ GPS не найден. Для карты загрузите видео вместе с .srt в веб-приложении.",
                    "ℹ️ No GPS found. For a map, upload the video with its .srt in the web app."),
    "note": _s("Natijalar rang va shaklga asoslangan taxminiy baho, dalada tekshiring.",
               "Оценка приблизительная (цвет и форма), проверьте в поле.",
               "Estimate based on colour and shape, verify in the field."),
}


def t(lang, key, **kw):
    e = T[key]
    s = e.get(lang) or e["uz"]
    return s.format(**kw) if kw else s


def bar(pct, thr, n=10):
    """Chegaraga nisbatan to'ldiriladigan shkala: chegarada yarmi, 2x chegarada to'liq."""
    fill = max(0, min(n, round(pct / max(thr, 0.01) * n / 2)))
    if pct > 0 and fill == 0:
        fill = 1
    return "▰" * fill + "▱" * (n - fill)


def share_bar(share, n=10):
    fill = max(0, min(n, round(share * n)))
    if share > 0 and fill == 0:
        fill = 1
    return "▰" * fill + "▱" * (n - fill)


# ---------------- tugmalar ----------------
def web_url():
    """Veb-ilova manzili (faqat https: Telegram boshqasini qabul qilmaydi)."""
    u = (os.environ.get("WEB_URL") or os.environ.get("KEEPALIVE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    return u if u.startswith("https://") else ""


def menu_kb(lang):
    rows = [[(t(lang, "btn_photo"), "m:photo"), (t(lang, "btn_video"), "m:video")],
            [(t(lang, "btn_cmp"), "m:cmp")]]
    if web_url():
        rows.append([(t(lang, "btn_web"), web_url())])
    rows += [[(t(lang, "btn_set"), "m:set"), (t(lang, "btn_lang"), "m:lang")],
             [(t(lang, "btn_help"), "m:help")]]
    return kb(rows)


def after_kb(lang, again="m:photo", again_key="btn_more_photo"):
    return kb([[(t(lang, again_key), again), (t(lang, "btn_menu"), "m:menu")]])


def cancel_kb(lang):
    return kb([[(t(lang, "btn_cancel"), "m:menu")]])


def settings_kb(lang, cur):
    rows = []
    for k in ("sens", "std", "tough"):
        mark = "● " if k == cur else "○ "
        rows.append([(f"{mark}{t(lang, 'p_' + k)} · {t(lang, 'p_' + k + '_d')}", f"s:{k}")])
    rows.append([(t(lang, "btn_menu"), "m:menu")])
    return kb(rows)


def lang_kb(cur):
    return kb([[(("● " if k == cur else "") + v, f"l:{k}") for k, v in LANGS.items()]])


# ---------------- kartalar ----------------
def photo_card(lang, out):
    info, th = out.info, out.th
    key = info["primary"]
    L = lang if lang in ("uz", "ru", "en") else "uz"
    lines = [t(lang, "res_title"), ""]
    head = f"{ICON[key]} <b>{escape(tr(L, 'cat_' + key))}</b>"
    lines.append(head)
    if key in PROBLEM_KEYS:
        lines.append(f"{LEVEL[info['level']]} {t(lang, 'level')}: <b>{escape(tr(L, 'lvl_' + info['level']))}</b>"
                     f"  ·  <b>{info['primary_pct']:.0f}%</b>")
    elif info.get("quality_issue"):
        lines.append(f"<i>{escape(tr(L, info['quality_issue']))}</i>")
    lines.append("")
    if key != "sifatsiz":
        thr = {"suvsizlik": th.stress_pct, "quruq_tuproq": th.dry_soil_pct, "begona_ot": th.weed_pct}
        rows = []
        for k in PROBLEM_KEYS:
            p = info[k + "_pct"]
            mark = "⚠️" if p >= thr[k] else "✅"
            rows.append(f"{ICON[k]} {t(lang, 'row_' + k)}\n    {bar(p, thr[k])} <b>{p:.1f}%</b> {mark}")
        lines += rows
        lines.append(f"\n🌱 {t(lang, 'green')}: <b>{info['green_pct']:.0f}%</b>")
        lines.append(f"<i>{t(lang, 'legend')}</i>")
    lines.append(f"\n💡 <b>{t(lang, 'advice')}</b>\n{escape(tr(L, 'adv_' + key))}")
    if out.gps:
        la, lo = out.gps
        lines.append(f"\n{t(lang, 'gps')}: <a href=\"https://maps.google.com/?q={la:.6f},{lo:.6f}\">{la:.5f}, {lo:.5f}</a>")
    return "\n".join(lines)


def pair_card(lang, out):
    r = out.res
    L = lang if lang in ("uz", "ru", "en") else "uz"
    head = t(lang, "pair_changed") if r.changed else t(lang, "pair_same")
    lines = [t(lang, "pair_title"), "", f"{SEV[r.severity] if r.changed else '🟢'} <b>{head}</b>", "",
             f"🥀 {t(lang, 'pair_dmg')}: <b>{r.damaged_percent:.1f}%</b>",
             f"🌱 {t(lang, 'pair_growth')}: <b>{r.growth_percent:.1f}%</b>",
             f"📍 {t(lang, 'pair_spots')}: <b>{r.hotspot_count}</b>"]
    if r.changed:
        lines.append(f"{SEV[r.severity]} {t(lang, 'pair_sev')}: <b>{escape(tr(L, 'lvl_' + r.severity))}</b>")
    warn = []
    for level, k, params in r.notes:
        if level in ("warn", "error"):
            warn.append(f"{'⛔' if level == 'error' else '⚠️'} {escape(tr(L, k, **params))}")
    if warn:
        lines += [""] + warn[:3]
    lines.append(f"\n<i>{t(lang, 'pair_panel')}</i>")
    return "\n".join(lines)


def video_card(lang, out):
    L = lang if lang in ("uz", "ru", "en") else "uz"
    total = max(out.total, 1)
    lines = [t(lang, "vid_title"), ""]
    info = out.info or {}
    lines.append(f"🎞 {t(lang, 'vid_frames')}: <b>{out.total}</b>")
    if info.get("duration_s"):
        lines.append(f"⏱ {t(lang, 'vid_dur')}: <b>{info['duration_s']:.0f} s</b>")
    lines.append("")
    for k in ("suvsizlik", "quruq_tuproq", "begona_ot", "muammosiz", "sifatsiz"):
        n = out.counts.get(k, 0)
        if k == "sifatsiz" and not n:
            continue
        lines.append(f"{ICON[k]} {escape(tr(L, 'cat_' + k))}\n    {share_bar(n / total)} <b>{n}</b>  ({100 * n / total:.0f}%)")
    flagged = [k for k in PROBLEM_KEYS if out.counts.get(k, 0)]
    if flagged:
        lines.append("\n💡 <b>" + t(lang, "advice") + "</b>")
        for k in flagged:
            lines.append(f"{ICON[k]} {escape(tr(L, 'adv_' + k))}")
    lines.append("\n" + t(lang, "vid_files"))
    if not out.kml_bytes:
        lines.append(t(lang, "vid_nogps"))
    return "\n".join(lines)


def progress_text(lang, frac, title_key="video_progress"):
    pct = int(max(0.0, min(1.0, frac)) * 100)
    return f"{t(lang, title_key)}\n\n{share_bar(frac, 16)}  <b>{pct}%</b>"

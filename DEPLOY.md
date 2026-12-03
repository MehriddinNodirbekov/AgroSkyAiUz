# AgroSky AI: GitHub, server va Telegram bot

## 1. GitHub'ga yuklash (Windows, VS Code terminali)
```
git init
git add .
git commit -m "AgroSky AI v3.4: bot + keep-alive"
git branch -M main
git remote add origin https://github.com/<login>/agrosky-ai.git
git push -u origin main
```
`.env` va `.venv` yuklanmaydi (`.gitignore` da bor). Token hech qachon GitHub'ga tushmasligi kerak.

## 2. Telegram bot yaratish
1. Telegramda **@BotFather** → `/newbot` → nom va username bering.
2. U bergan **token** ni oling (`123456:ABC...`).
3. Tokenni faqat serverning **Environment** bo'limiga yozasiz (`TELEGRAM_BOT_TOKEN`).

## 3. Render'ga joylash (bepul tarif)
1. render.com → **New → Blueprint** → GitHub repo'ni tanlang (`render.yaml` o'qiladi).
2. `TELEGRAM_BOT_TOKEN` ni kiriting. Ixtiyoriy: `ALLOWED_USERS`, `APP_PASSWORD`.
3. Deploy tugagach manzil chiqadi: `https://agrosky-ai.onrender.com`.

Boshqa hostlarda (Railway, VPS, Fly.io): `Dockerfile` tayyor, start buyrug'i `python server.py`.

## 4. 15 daqiqada o'chib qolish muammosi
Bepul tarifda 15 daqiqa so'rov kelmasa server uxlaydi. Bot ham shu bilan o'chadi. Uch qatlamli yechim:

| Qatlam | Nima qiladi | Sozlash |
|---|---|---|
| **Ichki ping** (`server.py`) | server o'zini ochiq manzil orqali har ~10 daqiqada chaqiradi | Render'da avtomatik (`RENDER_EXTERNAL_URL`). Boshqa hostda `KEEPALIVE_URL` yozing |
| **GitHub Actions** (`keepalive.yml`) | tashqaridan har 10 daqiqada ping | Repo → Settings → Variables → `APP_URL` = ilova manzili |
| **UptimeRobot** (tavsiya) | tashqaridan har 5 daqiqada ping | uptimerobot.com → New monitor → HTTP(s) → `https://.../_stcore/health` |

Muhim:
- Server allaqachon uxlab qolgan bo'lsa, ichki ping uni uyg'ota olmaydi. Shuning uchun kamida **bitta tashqi ping** (UptimeRobot) qo'ying.
- GitHub Actions cron ba'zan kechikadi, repo 60 kun faolsiz qolsa o'chiriladi. Shu sabab u zaxira.
- Render bepul tarifida oyiga 750 soat bor: bitta servis 24/7 ishlasa yetadi.
- Bepul serverda disk vaqtinchalik: natijalar qayta ishga tushganda o'chadi. Bot foydalanuvchi sozlamalarini ham yo'qotishi mumkin.
- Bot **faqat bitta nusxada** ishlashi kerak. Kompyuteringizda ham xuddi shu token bilan ishga tushirsangiz `409 Conflict` chiqadi. Sinash uchun alohida test bot yarating.

## 5. Botni kompyuterda sinash
```
set TELEGRAM_BOT_TOKEN=123456:ABC...
python -m bot.main
```

## 6. Bot imkoniyatlari
- 📷 rasm tahlili: suv yetishmasligi, quruq tuproq, begona o't, tavsiya, GPS (rasm «Fayl» sifatida yuborilsa)
- 🎥 video tahlili: kadrlar, eng muammoli 4 ta kadr, `report.csv`, `problems.kml`, `report.txt`
- 🔁 ikki sanani solishtirish: zararlangan joylar paneli
- ⚙️ sezgirlik (3 daraja), 🌐 til (uz/ru/en)
- 🌐 veb-ilovaga o'tish tugmasi va `/web` buyrug'i (Render'da manzil avtomatik; boshqa hostda `WEB_URL` yozing)
- `/id` ID ni ko'rsatadi; `ALLOWED_USERS` bilan botni yopiq qilish mumkin

Cheklov: Telegram botlar 20 MB gacha fayl qabul qiladi. Katta dron videolari uchun veb-ilovadan foydalaning.

## 7. Muammolar
- Bot javob bermayapti → Render **Logs** da `Bot ishga tushdi` yozuvini qidiring; token to'g'rimi?
- `409 Conflict` → boshqa joyda shu token bilan bot ishlayapti.
- Veb-ilovada fayl yuklashda 403 → muhitga `STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false` qo'shing.
- Xotira yetmasa (512 MB) → `BOT_MAX_FRAMES=30` qo'ying.

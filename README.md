<p align="center"><img src="assets/logo_wide.png" width="380" alt="AgroSky AI"></p>

# AgroSky AI

*Dron va sun'iy intellekt bilan ekin monitoringi.*

Yuqoridan (dron/sun'iy yo'ldosh) olingan dala rasmlarini ikki vaqt (t1, t2) bo'yicha solishtirib,
o'zgarish bo'lgan juftliklarni tanlaydi va zararlangan ekin maydonlarini aniqlaydi.

## Tez boshlash (VS Code)
1. `File > Open Folder` -> `crop-change-monitor`
2. **Windows:** `setup.bat` ustiga ikki marta bosing. **macOS/Linux:** terminalda `bash setup.sh`
   (yoki VS Code: `Ctrl+Shift+P` -> *Tasks: Run Task* -> **1) Setup**)
3. Interpreter tanlang: `Ctrl+Shift+P` -> *Python: Select Interpreter* -> `.venv`
4. Demo: **F5** (Run button) yoki *Tasks: Run Task* -> **2) Run demo**
5. Natijalar: `outputs/` (`report.txt`, `report.json`, `report.csv`, `selected_changed/`, `pairs/`)

## O'z rasmlaringiz bilan
`data/sample_t1/` ga eski, `data/sample_t2/` ga yangi rasmlarni **bir xil nom** bilan qo'ying (masalan `a1.jpg`), keyin:
`python main.py` (yoki task **3**). Sozlamalar: `src/config.py`, yoki `--drop-thr 0.12 --min-percent 1`.

## Ishlash bosqichlari
1. Juftliklarni nom bo'yicha topish -> 2. ORB + homography (zaxira: ECC) bilan moslashtirish ->
3. Kanal medianasi bo'yicha yorug'likni tenglashtirish -> 4. Chromatic ExG (2g-r-b) farqi ->
5. Morfologiya + kontur (o'choqlar) -> 6. Zararlangan ulush %, saralash, hisobot.

## Local o'rnata olmasangiz
- **Colab:** `colab/crop_monitor_colab.ipynb` ni Colab'da oching, zip yuklang.
- **GitHub Actions:** repo'ga push qiling -> *Actions > demo* -> `outputs` artifact.

## Eslatma
ExG faqat RGB rasmlarda ishlaydi va real dalada (soya, bulut, o'sish fazasi) yolg'on signal berishi mumkin.
Haqiqiy ma'lumotda `exg_drop_thr` va `min_blob_area` ni sozlang; aniq tashxis uchun agronom ko'rigi kerak.

## Interfeys (veb-sahifa)
`run_app.bat` (Windows) yoki `bash run_app.sh` ni ishga tushiring. Brauzerda sahifa ochiladi:
rasmlarni sudrab tashlang, slayderlar bilan sezgirlikni sozlang, natija va **diagnostika** (nima muammo)ni ko'ring,
CSV/JSON yuklab oling. Rasm yuklamasdan sinash uchun chap paneldan **Demo** ni yoqing.

## Dron
Batafsil: `DRONE_GUIDE.md` (suratga olish qoidalari, `scripts/prepare_pairs.py`, `scripts/watch_folder.py`).

## Video va muammo turlari (yangi)
Interfeysda 3 rejim bor:
1. **Dron videosi** - videoni yuklang (yoki yo'lini yozing). Dastur har N soniyada eng aniq kadrni ajratadi,
   har birini tahlil qiladi va `outputs/video_<vaqt>/` ichiga joylaydi:
   - `1_frames/` - ajratilgan kadrlar
   - `2_sorted/01_suvsizlik`, `02_quruq_tuproq`, `03_begona_ot`, `04_muammosiz`, `05_sifatsiz` - muammo bo'yicha ajratilgan, belgilangan rasmlar
   - `report.csv`, `report.json`, `report.txt`
2. **Rasmlar papkasi** - 20+ rasm bo'lgan papka yo'lini yozing, shu tarzda tahlil qilinadi.
3. **t1/t2** - ikki sana solishtirish (avvalgidek).

Konsolda ishlatish: `python -c "from src.field_scan import scan_video; scan_video('video.mp4','outputs/run1')"`
Sinov: `python tests/test_problems.py`

**Eslatma:** muammo turlari rang va shaklga asoslangan taxminiy baho (RGB kamera). Begona o't va suv yetishmasligi
soya, ekin turi, o'sish fazasi bilan adashishi mumkin. Real rasmlarda yon paneldagi chegaralarni sozlang.

## v3: til, telefon, exe, server, GPS
- **Til:** chap paneldan O'zbekcha / Русский / English.
- **Tungi rejim:** yuqori o'ngdagi ⋮ -> Settings -> Theme (Windows rejimiga ham moslashadi). Interfeysda shisha (blur) uslubi.
- **Telefon/planshet:** `run_app_lan.bat` bilan ishga tushiring, chap panelda chiqadigan `http://192.168.x.x:8501` manzilni telefon brauzerida oching (bir xil Wi-Fi).
- **GPS xarita:** rasm EXIF yoki videoning `.srt` (DJI) faylida GPS bo'lsa, muammolar xaritada ko'rinadi va `problems.kml` (Google Earth / My Maps) yoziladi.
- **exe:** `build_exe.bat` -> `dist\CropMonitor\CropMonitor.exe`; Setup.exe uchun `installer.iss` (Inno Setup).
- **Server:** `docker compose up -d --build` (parol: `APP_PASSWORD`). Natijalar `server_data/` da.

## Brend
Logotip va ikonkalar `assets/` papkasida (SVG, PNG, ICO). Ranglarni o'zgartirish uchun `scripts/make_assets.py` ni tahrirlab qayta ishga tushiring.
`create_shortcut.bat` - ish stolida "AgroSky AI" yorlig'ini yaratadi (logotip bilan).

## v3.3: AI agent (chuqur rasm tahlili)
Chap paneldagi **🤖 AI agent** bo'limida yoqiladi (Video va Rasmlar papkasi rejimlarida). Lokal rang-shakl tahlili saqlanadi,
AI esa har bir kadr uchun ekin turi, o'sish bosqichi, muammolar (kasallik/zararkunanda "ehtimoliy" deb), ishonch darajasi va maslahat beradi.
- **Provayder:** *Claude (Anthropic)* yoki *OpenAI-mos server* (OpenAI, Gemini, OpenRouter, Ollama, vLLM yoki o'z agent serveringiz: `http://192.168.1.50:8000/v1`).
- **API kalit:** maydonga kiriting, yoki muhit o'zgaruvchisi: `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `AGROSKY_AI_KEY` (manzil `AGROSKY_AI_URL`, model `AGROSKY_AI_MODEL`).
- **Xarajat nazorati:** "faqat muammo topilgan kadrlar" rejimi va "maks. kadrlar" chegarasi.
- **Saralash:** "AI hukmi bo'yicha" yoqilsa, AI ishonchi >= 0.6 bo'lganda kadr AI aytgan papkaga tushadi.
- Natija `report.csv/json` ga `ai_*` ustunlari, `report.txt` ga AI bo'limi, interfeysda har bo'lim ostida "AI xulosalari" sifatida qo'shiladi.
- Sozlamalar "Saqlash" bosilsa `~/AgroSkyAI/ai_settings.json` ga yoziladi (kalit ochiq matnda!). Rasmlar tashqi serverga ketishini unutmang.
- Sinov (internetsiz): `python tests/test_ai_agent.py`.

## EXE ni GitHub orqali qurish (Windows kerak emas)
Repo'ni GitHub'ga yuklang -> **Actions -> build-exe -> Run workflow**. Tugagach *Artifacts* ichidan `AgroSky-windows` ni yuklab oling:
`AgroSky-win64.zip` (ochib, `AgroSky.exe` ni ishga tushirish) va `Output/AgroSky-AI-Setup.exe` (o'rnatuvchi).
Windows kompyuteringiz bo'lsa: `build_exe.bat`. Boshqa noutbukda Python o'rnatish shart emas; API kalitni har noutbukda interfeysdan kiriting
(kalitni exe ichiga qo'shmang: uni ajratib olish mumkin).

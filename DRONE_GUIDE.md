# Dron bilan ishlash qo'llanmasi

## Asosiy g'oya
Dron **rasm oladi**, bu dastur esa rasmlarni **kompyuterda tahlil qiladi**. Kodni dronning ichiga
"o'rnatish" odatda shart emas (va ko'p DJI modellarida mumkin ham emas). Ulash uch darajada bo'ladi:

| Daraja | Qanday | Qiyinligi | Qachon |
|---|---|---|---|
| A. Qo'lda | SD karta -> kompyuter -> `data/` papkalar yoki `app.py` ga yuklash | juda oson | **Boshlash uchun shu** |
| B. Yarim avtomatik | Rasmlar Wi-Fi/bulut (Google Drive, Syncthing) orqali kompyuterga tushadi, `scripts/watch_folder.py` o'zi tahlil qiladi | oson | Dala yonida noutbuk bilan |
| C. To'liq integratsiya | Dron ichida kompyuter (Raspberry Pi/Jetson) + ArduPilot/PX4 (MAVLink), yoki DJI SDK | qiyin | Real vaqtda tahlil kerak bo'lsa |

DJI SDK (Mobile SDK, Payload SDK, Cloud API) faqat ayrim modellarni qo'llab-quvvatlaydi.
O'z modelingiz uchun DJI rasmiy hujjatidan tekshiring.

## 1. Suratga olish qoidalari (eng muhim qism)
Dastur t1 va t2 ni piksel-piksel solishtiradi, shuning uchun ikki uchish **bir xil** bo'lishi kerak:

1. **Bir xil marshrut.** Avtomatik uchish rejasidan (waypoint) foydalaning: DJI Fly/Litchi, Mission Planner yoki QGroundControl. Marshrutni saqlab, ikkinchi uchishda aynan shuni ishlating.
2. **Bir xil balandlik** (masalan 30-60 m) va **kamera to'g'ri pastga** (gimbal -90°).
3. **Bir xil vaqt:** kunning bir paytida (soat 10:00-14:00 yaxshi), bir xil ob-havo. Bulut va soya soxta "zararlanish" beradi.
4. **Aniq rasm:** tez shutter, fokus cheksizlikda, shamolsiz kun. Xira rasmni dastur ogohlantiradi.
5. **Kamera sozlamalari bir xil:** avto-eksposeni o'chirish yoki bir xil qo'yish, oq balansni qo'lda tanlash.
6. **Kuzatish davri:** zararlanishni ushlash uchun 1-2 haftada bir marta.

## 2. Rasmlarni dasturga berish
DJI fayllari har uchishda har xil nomlanadi (`DJI_0001.JPG`). Dastur esa **bir xil nom** kutadi.
Buni tayyorlash skripti hal qiladi:

```
.venv\Scripts\python.exe scripts\prepare_pairs.py --flight1 "D:\uchish_may" --flight2 "D:\uchish_iyun"
```
U ikkala uchishdagi rasmlarni tartib bo'yicha `wp_001`, `wp_002`... deb nomlab `data/sample_t1` va `data/sample_t2` ga nusxalaydi.
(Rasmlar soni teng bo'lmasa to'xtaydi, demak marshrut bir xil emas.)

Keyin: `run_app.bat` (interfeys) yoki `python main.py` (hisobot).

## 3. Avtomatik kuzatish (B daraja)
Dala yonida rasmlar papkaga tushib turadigan bo'lsa:
```
.venv\Scripts\python.exe scripts\watch_folder.py --t1 data\sample_t1 --t2 data\sample_t2
```
Yangi juftlik tushishi bilan tahlil qilinadi, o'zgarish bo'lsa `!!! O'ZGARISH` deb chiqaradi,
natija `outputs/live/live_report.csv` ga yoziladi.

## 4. Dron ichida ishlatish (C daraja, kelajak uchun)
- Dron: ArduPilot yoki PX4 asosidagi o'z yig'ma dron.
- Bort kompyuteri: Raspberry Pi 4/5 yoki Jetson Nano, USB/CSI kamera.
- Aloqa: `pymavlink` yoki `dronekit` orqali uchish kontrolleridan GPS va balandlik olinadi.
- Jarayon: waypoint'da surat olish -> rasmni GPS bilan saqlash -> shu kodni bortda yoki yer stansiyasida ishlatish.
Buni boshlashdan oldin A va B darajalarda dastur real rasmlarda ishonchli ishlashini tekshiring.

## 5. Kamera va aniqlik haqida
- Oddiy RGB kamerada ishlatilgan **ExG** indeksi aniq tashxis bermaydi: soya, tuproq rangi, o'sish fazasi ta'sir qiladi.
- Aniqroq natija uchun **multispektral kamera** (NIR kanalli) va **NDVI** kerak. Bunday kamera bo'lsa, NDVI qo'shib berish mumkin.
- Dastur zararni "aniqlamaydi", faqat **shubhali joylarni ko'rsatadi**. Sababi (kasallik, zararkunanda, suv yetishmasligi) agronom ko'rigida aniqlanadi.

## 6. Qonuniy jihat
Dron uchirish uchun ro'yxatdan o'tish va uchish ruxsati talab qilinishi mumkin (O'zbekistonda ham).
Uchishdan oldin mahalliy qoidalarni va ruxsat olish tartibini tekshiring.

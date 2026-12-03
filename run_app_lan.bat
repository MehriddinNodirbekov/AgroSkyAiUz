@echo off
rem Telefon/planshetdan ochish uchun (bir xil Wi-Fi). Birinchi marta Windows xavfsizlik oynasi chiqsa "Ruxsat berish"ni bosing.
cd /d "%~dp0"
set CROP_LAN=1
if not exist ".venv\Scripts\python.exe" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py --server.address 0.0.0.0
pause

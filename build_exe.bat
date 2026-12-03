@echo off
rem AgroSky AI: Windows'da AgroSky.exe ni quradi (PyInstaller). Internet kerak. Natija: dist\AgroSky\AgroSky.exe
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call setup.bat
.venv\Scripts\python.exe -m pip install --upgrade pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --name AgroSky --onedir --console --icon assets\agrosky.ico ^
  --paths . --collect-all streamlit --copy-metadata streamlit ^
  --hidden-import cv2 --hidden-import pandas --hidden-import numpy --hidden-import PIL ^
  --collect-submodules src ^
  --add-data "app.py;." --add-data "src;src" --add-data ".streamlit;.streamlit" --add-data "assets;assets" ^
  launcher.py
echo.
echo Tayyor: dist\AgroSky\AgroSky.exe  (butun dist\AgroSky papkasini boshqa kompyuterga ko'chirish mumkin)
echo O'rnatuvchi (Setup.exe) kerak bo'lsa: Inno Setup bilan installer.iss ni oching va Compile bosing.
pause

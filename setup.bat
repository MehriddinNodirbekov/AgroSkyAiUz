@echo off
rem Windows: ustiga ikki marta bosing yoki:  setup.bat demo
if /I "%1"=="demo" (powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" -Demo) else (powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1")
pause

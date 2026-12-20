@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Robot Mini Server
if not exist .env (
  echo Chua co file .env - dang tao voi ADMIN_KEY mac dinh...
  for /f %%i in ('powershell -NoProfile -Command "[guid]::NewGuid().ToString('N')"') do set ADMINKEY=%%i
  echo ADMIN_KEY=%ADMINKEY%> .env
  echo Da tao .env voi ADMIN_KEY ngau nhien - mo file .env xem khoa quan tri.
)
python --version >nul 2>&1
if errorlevel 1 (
  echo Chua cai Python! Vao python.org tai Python, nho tick "Add python.exe to PATH" khi cai.
  pause
  exit /b
)
echo Dang chay Robot Mini Server o cong 8766... De nguyen cua so nay, dung dong.
echo Dia chi may tinh nay:
ipconfig | findstr /i "IPv4"
python run.py
echo Server da dung.
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang tim server MILO tren cong 8765...
set "FOUND=0"
for /f "tokens=5" %%a in ('netstat -ano ^| findstr /R /C:":8765 .*LISTENING"') do (
  set "FOUND=1"
  echo Dung server (PID %%a)...
  taskkill /F /PID %%a >nul 2>nul
)
if "%FOUND%"=="0" (
  echo Khong thay server nao dang chay tren cong 8765.
) else (
  echo Xong. Gio mo lai run.bat ban moi duoc.
)
pause

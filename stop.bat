@echo off
chcp 65001 >nul
echo Dang tat server MILO...
set "FOUND=0"
REM Cach 1: tim tien trinh dang nghe cong 8765.
for /f "tokens=5" %%a in ('netstat -ano ^| findstr /R /C:":8765 .*LISTENING"') do (
  set "FOUND=1"
  echo - Dung server tren cong 8765 (PID %%a)...
  taskkill /F /PID %%a >nul 2>nul
)
REM Cach 2: diet luon cac tien trinh MILO bang ten lenh chay - de phong
REM server khong nam tren cong 8765, hoac desktop pet (milo_desktop.py)
REM tu khoi dong lai server sau khi bi tat. Cung diet ca ban MILO.exe.
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe' -or $_.Name -eq 'MILO.exe' } | Where-Object { $_.CommandLine -match 'server.py|milo_desktop.py|MILO.exe' } | ForEach-Object { Write-Host ('- Dung tien trinh MILO (PID ' + $_.ProcessId + ')...'); Stop-Process -Id $_.ProcessId -Force }" 2>nul
timeout /t 2 /nobreak >nul
REM Kiem tra lai cong 8765.
netstat -ano | findstr /R /C:":8765 .*LISTENING" >nul 2>nul
if %errorlevel%==0 (
  echo [LOI] Cong 8765 van co tien trinh dang nghe. Hay chup man hinh cua so nay gui cho Muse.
) else (
  echo [OK] Server MILO da tat han.
)
REM Roi khoi thu muc du an truoc khi dung lai - neu cua so nay van mo
REM trong thu muc du an thi chinh no se khoa thu muc, khong xoa duoc.
cd /d "%TEMP%"
echo Gio co the xoa / cap nhat thu muc du an. Nhan phim bat ky de dong cua so nay.
pause

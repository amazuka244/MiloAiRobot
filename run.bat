@echo off
chcp 65001 >nul
cd /d "%~dp0"
REM Kiem tra thu muc: run.bat phai chay trong thu muc du an THAT (da giai
REM nen day du), noi co backend\server.py ngay ben canh. Neu mo run.bat
REM truc tiep trong cua so ZIP (chua giai nen) thi Windows chi giai nen
REM tam minh run.bat ra thu muc tam, khong co backend -> khong chay duoc.
REM Day la ly do hay gap nhat khien "mo run khong chay" o cho khac ma
REM mo trong thu muc Desktop (noi da giai nen) thi lai chay.
if not exist backend\server.py (
  echo [LOI] Khong thay backend\server.py ben canh run.bat.
  echo.
  echo Co nghia la run.bat dang chay SAI CHO - thuong la mo truc tiep
  echo trong cua so ZIP ma chua giai nen, hoac chi copy rieng file run.bat
  echo ra cho khac ma khong copy ca thu muc du an.
  echo.
  echo Cach dung: giai nen file ZIP ra mot thu muc that (vi du Desktop
  echo hoac C:\MILO), roi mo run.bat TRONG thu muc do. Hoac chay
  echo cai-dat.bat mot lan de cai MILO vao C:\MILO va co bieu tuong
  echo MILO tren Desktop, tu do chi can bam dup vao bieu tuong do.
  pause
  exit /b 1
)
if exist VERSION (
  set /p APPVER=<VERSION
) else (
  set "APPVER=?"
)
echo ==========================================
echo        MILO AI ROBOT - V1 - Phien ban %APPVER%
echo        Tu tat server cu + tu cai giong neural
echo ==========================================
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  set "PY=python"
)
echo Python: %PY%
REM Neu server MILO cu van dang chay (chiem cong 8765) thi tat no di
REM roi moi chay ban moi - khoi can chay stop.bat truoc nua. Cung tat
REM desktop pet neu dang chay - khong thi no se tu khoi dong lai server
REM cu trong luc pip dang cai giong, lam server moi khong mo cong duoc.
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe' -or $_.Name -eq 'MILO.exe' } | Where-Object { $_.CommandLine -match 'server.py|milo_desktop.py|MILO.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul
netstat -ano | findstr /R /C:":8765 .*LISTENING" >nul 2>nul
if %errorlevel%==0 (
  echo Thay server cu dang chay - dang tat no...
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr /R /C:":8765 .*LISTENING"') do taskkill /F /PID %%a >nul 2>nul
  timeout /t 2 /nobreak >nul
  echo Da tat server cu.
)
REM Giong neural cua MILO can thu vien edge-tts. Neu may chua co thi
REM cai mot lan duy nhat (mien phi, khong can key); tu lan sau chay ngay.
REM Sau khi cai, kiem tra lai ngay va bao ro [OK] hay [LOI] - neu pip
REM that bai (mang, quyen, pip hong) thi phai thay chu [LOI] chu khong
REM im lang chay tiep bang giong trinh duyet nhu truoc nua.
REM Thu vien giong (edge-tts) nam san trong thu muc vendor cua du an -
REM khong can pip cai nua. Them vendor vao PYTHONPATH de ca buoc kiem
REM tra o day lan server deu tim thay no; neu vendor thieu thi van cai
REM bang pip nhu cu.
if exist vendor\edge_tts (
  set "PYTHONPATH=%~dp0vendor;%PYTHONPATH%"
)
%PY% -c "import edge_tts" 2>nul
if %errorlevel%==0 goto :have_voice
echo Dang cai giong neural (edge-tts) - chi lan dau, cho pip chay xong...
%PY% -m pip install edge-tts
%PY% -c "import edge_tts" 2>nul
if %errorlevel%==0 (
  echo [OK] Da cai xong giong neural.
) else (
  echo [LOI] Khong cai duoc edge-tts - MILO se dung tam giong trinh duyet.
  echo Hay chup man hinh cua so nay gui cho Muse de xem pip bao loi gi.
)
:have_voice
%PY% backend\server.py
echo.
echo Server da dung (ma loi: %errorlevel%). Neu thay loi o tren, chup man hinh gui cho Muse.
pause

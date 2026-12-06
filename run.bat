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
REM roi moi chay ban moi - khoi can chay stop.bat truoc nua.
netstat -ano | findstr /R /C:":8765 .*LISTENING" >nul 2>nul
if %errorlevel%==0 (
  echo Thay server cu dang chay - dang tat no...
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr /R /C:":8765 .*LISTENING"') do taskkill /F /PID %%a >nul 2>nul
  timeout /t 2 /nobreak >nul
  echo Da tat server cu.
)
REM Giong neural cua MILO can thu vien edge-tts. Neu may chua co thi
REM cai mot lan duy nhat (mien phi, khong can key); tu lan sau chay ngay.
REM Ghi chu ky thuat: dung || thay vi kiem tra %errorlevel% trong khoi
REM lenh, vi %errorlevel% trong khoi se khong cap nhat sau moi lenh.
%PY% -c "import edge_tts" 2>nul || (
  echo Dang cai giong neural (edge-tts) - chi lan dau, cho pip chay xong...
  %PY% -m pip install edge-tts
)
%PY% backend\server.py
echo.
echo Server da dung (ma loi: %errorlevel%). Neu thay loi o tren, chup man hinh gui cho Muse.
pause

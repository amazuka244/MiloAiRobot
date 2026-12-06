@echo off
chcp 65001 >nul
cd /d "%~dp0"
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

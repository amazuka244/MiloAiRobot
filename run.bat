@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo        MILO AI ROBOT - V1
echo ==========================================
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  set "PY=python"
)
echo Python: %PY%
REM Neu server cu van dang chay (chiem cong 8765) thi bao ro, khong co
REM chay chong len roi crash voi loi kho hieu.
netstat -ano | findstr /R /C:":8765 .*LISTENING" >nul 2>nul
if %errorlevel%==0 (
  echo [LOI] Cong 8765 dang bi server MILO cu chiem.
  echo Hay chay stop.bat truoc, roi mo lai run.bat.
  pause
  exit /b 1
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

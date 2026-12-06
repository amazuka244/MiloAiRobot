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
REM Giong neural cua MILO can thu vien edge-tts. Neu may chua co thi cai
REM mot lan duy nhat (mien phi, khong can key); tu lan sau chay ngay.
%PY% -c "import edge_tts" 2>nul
if %errorlevel% neq 0 (
  echo Dang cai giong neural (edge-tts) - chi lan dau, cho mot chut...
  %PY% -m pip install -q edge-tts
  if %errorlevel% neq 0 (
    echo [CANH BAO] Khong cai duoc edge-tts (mat mang hoac pip loi).
    echo MILO van chay, nhung se dung giong robot cua trinh duyet.
    echo Mo lai run.bat khi co mang de thu cai lai.
  )
)
%PY% backend\server.py
pause

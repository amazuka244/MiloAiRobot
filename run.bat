@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo        MILO AI ROBOT - V1 G0/G1
echo ==========================================
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 backend\server.py
) else (
  python backend\server.py
)
pause

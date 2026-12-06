@echo off
REM cai-dat.bat - Chay MOT LAN duy nhat sau khi giai nen ZIP.
REM - Copy du an vao C:\MILO (vi tri co dinh, khong phu thuoc Desktop).
REM - Tao bieu tuong "MILO" tren Desktop tro toi C:\MILO\run.bat.
REM Tu do chi can bam dup vao bieu tuong MILO tren Desktop, khoi can
REM nho thu muc du an nam o dau, khoi lo mo nham ban cu.
REM Thu muc data (tri nho cua be, bo nho dem giong) KHONG bi copy de -
REM neu cai lai tren ban cu thi tri nho cua be van nguyen ven.
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo        MILO AI ROBOT - CAI DAT MOT LAN
echo ==========================================
if not exist backend\server.py (
  echo [LOI] Khong thay backend\server.py ben canh cai-dat.bat.
  echo Hay giai nen file ZIP ra mot thu muc that roi chay cai-dat.bat
  echo TRONG thu muc do (khong mo truc tiep trong cua so ZIP).
  pause
  exit /b 1
)
echo Dang copy du an vao C:\MILO ...
mkdir C:\MILO 2>nul
robocopy . C:\MILO /E /XD .git data __pycache__ dist build /XF *.pyc >nul
echo Dang tao bieu tuong MILO tren Desktop ...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut($env:USERPROFILE + '\Desktop\MILO.lnk'); $s.TargetPath = 'C:\MILO\run.bat'; $s.WorkingDirectory = 'C:\MILO'; $s.Description = 'MILO AI ROBOT'; $s.Save()"
echo.
echo ==========================================
echo  Cai xong! Tu nay chi can bam dup vao
echo  bieu tuong MILO tren Desktop la chay.
echo  (MILO nam o C:\MILO, khong con phu thuoc
echo   vao thu muc Desktop hay thu muc giai nen nua.)
echo ==========================================
pause

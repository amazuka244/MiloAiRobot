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
if not exist C:\MILO\run.bat (
  echo [LOI] Copy that bai - khong thay C:\MILO\run.bat sau khi copy.
  echo Thu chay cai-dat.bat bang quyen Admin (chuot phai ^> Run as administrator).
  pause
  exit /b 1
)
echo [OK] Da copy xong vao C:\MILO.
echo Dang tao 2 bieu tuong tren Desktop (MILO va MILO Pet) ...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut($env:USERPROFILE + '\Desktop\MILO.lnk'); $s.TargetPath = 'C:\MILO\run.bat'; $s.WorkingDirectory = 'C:\MILO'; $s.Description = 'MILO AI ROBOT'; $s.Save(); $p = $ws.CreateShortcut($env:USERPROFILE + '\Desktop\MILO Pet.lnk'); $p.TargetPath = 'C:\MILO\desktop\run_pet.bat'; $p.WorkingDirectory = 'C:\MILO\desktop'; $p.Description = 'MILO Desktop Pet'; $p.Save()"
if not exist "%USERPROFILE%\Desktop\MILO.lnk" (
  echo [LOI] Khong tao duoc bieu tuong MILO tren Desktop.
  echo Thu chay cai-dat.bat bang quyen Admin (chuot phai ^> Run as administrator).
  pause
  exit /b 1
)
if not exist "%USERPROFILE%\Desktop\MILO Pet.lnk" (
  echo [CANH BAO] Khong tao duoc bieu tuong MILO Pet - bieu tuong MILO thi co roi.
  echo Chu tac ke van mo duoc bang C:\MILO\desktop\run_pet.bat.
  pause
  exit /b 0
)
echo.
echo ==========================================
echo  Cai xong! Tu nay:
echo  - Bam dup "MILO" tren Desktop: mo giao dien MILO.
echo  - Bam dup "MILO Pet" tren Desktop: mo chu tac ke tren man hinh.
echo  (MILO nam o C:\MILO, khong con phu thuoc
echo   vao thu muc Downloads hay thu muc giai nen nua.)
echo ==========================================
pause

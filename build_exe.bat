@echo off
chcp 65001 >nul
echo ================================================
echo  DONG GOI MILO.EXE (PyInstaller)
echo ================================================
where python >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua thay Python. Tai tai https://www.python.org/downloads/
  echo       Nhớ tick "Add python.exe to PATH" khi cài, rồi chạy lại file này.
  pause
  exit /b 1
)
python -m pip install --upgrade pyinstaller edge-tts
if errorlevel 1 ( echo [LOI] Khong cai duoc PyInstaller/edge-tts - kiem tra mang. & pause & exit /b 1 )
python -m PyInstaller MILO.spec --noconfirm
if errorlevel 1 ( echo [LOI] Dong goi that bai. & pause & exit /b 1 )
if not exist "dist\MILO\MILO_Data" mkdir "dist\MILO\MILO_Data"
copy /y ".env.example" "dist\MILO\.env.example" >nul
echo.
echo XONG! Mo thu muc dist\MILO va chay MILO.exe
echo - File .env (API key) nam canh MILO.exe
echo - Nao tu hoc cua MILO nam trong thu muc MILO_Data canh MILO.exe
echo - Muon gui cho may khac: nen ca thu muc dist\MILO gui di.
pause

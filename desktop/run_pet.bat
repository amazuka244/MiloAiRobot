@echo off
chcp 65001 >nul
echo Dang mo MILO Desktop Pet...
python "%~dp0milo_desktop.py"
if errorlevel 1 (
  echo [LOI] Can Python. Cai tai https://www.python.org/downloads/ (tick "Add python.exe to PATH").
  pause
)

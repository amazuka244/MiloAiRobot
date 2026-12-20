@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Dang ky robot - khop ma robot, khong can reset robot
echo ============================================
echo  DANG KY ROBOT - KHONG CAN RESET ROBOT
echo ============================================
echo.
echo Ma robot lay o 1 trong 2 cho:
echo  - Trang cai dat 192.168.4.1: Ma robot cua ban: robot-xxxxxx
echo  - Cua so server, dong [TU CHOI] ... robot-xxxxxx
echo.
set /p DEVICE_ID=Nhap ma robot (vd robot-a1b2c3): 
if "%DEVICE_ID%"=="" (
  echo Chua nhap ma robot.
  pause
  exit /b
)
echo.
echo Token robot dang dung nam trong file token-robot.txt (dong Token:).
echo Dan token do vao day thi robot khong phai cai lai gi het.
echo Bo trong = cap token moi, phai cai lai robot.
set /p OLD_TOKEN=Dan token cu (Enter de cap moi): 
powershell -NoProfile -Command "$k=(Get-Content .env | Where-Object {$_ -match '^ADMIN_KEY='}) -replace '^ADMIN_KEY=',''; $b=@{name='RobotMini1'; device_id='%DEVICE_ID%'}; if ('%OLD_TOKEN%' -ne '') { $b.token='%OLD_TOKEN%' }; $r=Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8766/admin/devices' -Headers @{'X-Admin-Key'=$k} -ContentType 'application/json' -Body ($b | ConvertTo-Json); Write-Host ''; Write-Host 'Device ID:' $r.device_id; Write-Host 'Token    :' $r.token; ('Device ID: '+$r.device_id+\"`r`nToken: \"+$r.token) | Out-File -Encoding utf8 token-robot.txt; Write-Host 'Da luu token-robot.txt. Neu vua dan token cu: noi thu luon, khong reset robot.'"
pause

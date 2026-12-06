@echo off
REM tat-pet.bat - Tat KHAN con tac ke desktop pet + server MILO.
REM Dung khi: pet cu chay mai khong tat duoc, hoac stop.bat cu khong
REM diet duoc pet (pet se tu khoi dong lai server sau khi bi tat).
REM Chi can bam dup vao file nay, khong can mo gi khac.
REM Sau khi tat xong, dong cua so nay lai roi moi xoa / cap nhat thu muc.
chcp 65001 >nul
echo Dang tat MILO (server + desktop pet)...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe' -or $_.Name -eq 'MILO.exe' } | Where-Object { $_.CommandLine -match 'server.py|milo_desktop.py|MILO.exe' } | ForEach-Object { Write-Host ('- Da tat tien trinh MILO (PID ' + $_.ProcessId + ')'); Stop-Process -Id $_.ProcessId -Force }" 2>nul
timeout /t 2 /nobreak >nul
netstat -ano | findstr /R /C:":8765 .*LISTENING" >nul 2>nul
if %errorlevel%==0 (
  echo [LOI] Cong 8765 van co tien trinh dang nghe.
) else (
  echo [OK] Da tat het server + pet.
)
REM Roi khoi thu muc hien tai truoc khi dung lai, de cua so nay khong
REM khoa thu muc.
cd /d "%TEMP%"
echo Xong. Dong cua so nay lai roi xoa / cap nhat thu muc.
pause

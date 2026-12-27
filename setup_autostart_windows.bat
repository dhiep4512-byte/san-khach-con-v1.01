@echo off
chcp 65001 >nul
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
  echo [LOI] Chua cai Python. Tai tai https://www.python.org/downloads/ va tick "Add python.exe to PATH".
  pause
  exit /b 1
)

python -c "import flask, waitress" >nul 2>&1
if errorlevel 1 (
  echo Dang cai Flask va Waitress...
  python -m pip install flask waitress
)

for /f "delims=" %%i in ('where pythonw 2^>nul') do (
  set "PY_BIN=%%i"
  goto :found_py
)
for /f "delims=" %%i in ('where python 2^>nul') do (
  set "PY_BIN=%%i"
  goto :found_py
)

:found_py
set "BRIDGE_SCRIPT=%~dp0bridge_server.py"
set "TASK_NAME=PropHunterBridgeAutoStart"

echo Dang tao Task Scheduler "%TASK_NAME%" de tu chay bridge_server.py khi dang nhap VM...
schtasks /Create /TN "%TASK_NAME%" /TR "\"%PY_BIN%\" \"%BRIDGE_SCRIPT%\"" /SC ONLOGON /RL HIGHEST /F
if errorlevel 1 (
  echo [LOI] Khong tao duoc Task Scheduler. Hay thu chay file nay bang "Run as administrator".
  pause
  exit /b 1
)

echo Dang khoi chay "%TASK_NAME%" ngay bay gio...
schtasks /Run /TN "%TASK_NAME%"

echo.
echo [XONG] Da cai tu khoi dong bridge_server.py khi VM dang nhap!
echo Luu y cho Windows Server VM (GCP/Azure):
echo - Neu VM tu reboot, Windows can tu dong dang nhap (Auto-Logon) de co phien giao dien cho Thorium chay.
echo - Neu muon chay ca khi chua dang nhap, co the doi /SC ONLOGON thanh /SC ONSTART (nhung Thorium can desktop session).
pause

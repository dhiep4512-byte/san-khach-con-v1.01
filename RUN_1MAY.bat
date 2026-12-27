@echo off
chcp 65001 >nul
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
  echo Chua cai Python. Tai tai https://www.python.org/downloads/ va nho tick "Add python.exe to PATH".
  pause
  exit /b 1
)
python -c "import flask, waitress" >nul 2>&1
if errorlevel 1 (
  echo Dang cai Flask va Waitress lan dau, vui long cho...
  python -m pip install flask waitress
)

start "PropHunter v1.01 (Thorium)" /min python bridge_server.py
timeout /t 3 /nobreak >nul

set "THORIUM=%LOCALAPPDATA%\Thorium\Application\thorium.exe"
if not exist "%THORIUM%" set "THORIUM=C:\Program Files\Thorium\Application\thorium.exe"
if not exist "%THORIUM%" set "THORIUM=C:\Program Files (x86)\Thorium\Application\thorium.exe"
if not exist "%THORIUM%" set "THORIUM=thorium.exe"

setlocal enabledelayedexpansion

:: Cua so Thorium 1 (Profile 1: Dashboard + bo link nhom 1)
set "URLS1="http://127.0.0.1:5050""
if exist "links_may1.txt" (
  for /f "usebackq delims=" %%a in ("links_may1.txt") do (
    set "L=%%a"
    if not "!L!"=="" set "URLS1=!URLS1! "!L!""
  )
)
start "" "%THORIUM%" "--user-data-dir=%~dp0thorium_profile_may1" --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --no-first-run --no-default-browser-check !URLS1!

:: Cho 2 giay roi mo Cua so Thorium 2 (neu co links_may1_edge2.txt)
set "URLS2="
if exist "links_may1_edge2.txt" (
  for /f "usebackq delims=" %%a in ("links_may1_edge2.txt") do (
    set "L=%%a"
    if not "!L!"=="" set "URLS2=!URLS2! "!L!""
  )
)
if not "!URLS2!"=="" (
  timeout /t 2 /nobreak >nul
  start "" "%THORIUM%" "--user-data-dir=%~dp0thorium_profile_may1_edge2" --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --no-first-run --no-default-browser-check !URLS2!
)

exit

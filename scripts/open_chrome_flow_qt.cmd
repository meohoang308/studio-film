@echo off
setlocal
REM ============================================================================
REM Launch Dedicated Isolated Chrome Profile for quytat.qt@gmail.com (Port 9226)
REM - Isolated user-data-dir: %LOCALAPPDATA%\Google\Chrome-Flow-Studio-QT
REM - Never touches Chrome Default User Data or acc1/acc2/acc3 studio profiles
REM - Disables background tab throttling so 3 parallel Flow Projects run at 3x speed
REM ============================================================================

set "CHROME_EXE=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME_EXE%" set "CHROME_EXE=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

set "PROFILE_DIR=%LOCALAPPDATA%\Google\Chrome-Flow-Studio-QT"
set "TARGET_URL=%~1"
if "%TARGET_URL%"=="" set "TARGET_URL=https://flow.google.com"
set "CDP_PORT=9226"

powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:9226/json/version' -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Chrome-Flow-Studio-QT quytat.qt@gmail.com is already active on CDP port 9226.
    exit /b 0
)

echo [LAUNCH] Chrome-Flow-Studio-QT quytat.qt@gmail.com at "%PROFILE_DIR%" on CDP port %CDP_PORT%...
start "" "%CHROME_EXE%" --remote-debugging-port=%CDP_PORT% --user-data-dir="%PROFILE_DIR%" --no-first-run --no-default-browser-check --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-renderer-backgrounding "%TARGET_URL%"
endlocal
exit /b 0

@echo off
setlocal
REM ============================================================================
REM Launch Chrome with Isolated Profile (%LOCALAPPDATA%\Google\Chrome-Flow-Studio)
REM - Avoids Chrome 136+/140+ "Allow remote debugging" popup (isolated user-data-dir)
REM - Auto-selects port 9222 (or 9223 if 9222 is held by Default Chrome returning 404)
REM - Zero API cost | Zero LLM tokens when used with scripts/flow_browser_zero_token.mjs
REM ============================================================================

set "CHROME_EXE=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME_EXE%" set "CHROME_EXE=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

set "PROFILE_DIR=%LOCALAPPDATA%\Google\Chrome-Flow-Studio"
set "TARGET_URL=%~1"
if "%TARGET_URL%"=="" set "TARGET_URL=https://flow.google.com/project/cc676596-0ffc-444c-9fe0-cb9e9a0fe113"

set "CDP_PORT=9222"
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:9222/json/version' -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } else { exit 2 } } catch { if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 404) { exit 2 } else { exit 1 } }" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Chrome-Flow-Studio is already active on CDP port 9222.
    exit /b 0
)
if %ERRORLEVEL% EQU 2 (
    set "CDP_PORT=9223"
    powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:9223/json/version' -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo [OK] Chrome-Flow-Studio is already active on CDP port 9223.
        exit /b 0
    )
)

echo Launching Chrome-Flow-Studio at "%PROFILE_DIR%" on CDP port %CDP_PORT%...
echo Sign into your Google account once in this isolated profile window.
start "" "%CHROME_EXE%" --remote-debugging-port=%CDP_PORT% --user-data-dir="%PROFILE_DIR%" --no-first-run --no-default-browser-check --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-renderer-backgrounding "%TARGET_URL%"
endlocal

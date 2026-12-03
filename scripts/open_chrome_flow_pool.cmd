@echo off
setlocal
REM ============================================================================
REM Launch 3 Isolated Chrome-Flow-Studio Profiles for 3 Independent Google Flow Accounts
REM   - Account 1 (acc1): Port 9223 | %LOCALAPPDATA%\Google\Chrome-Flow-Studio
REM   - Account 2 (acc2): Port 9224 | %LOCALAPPDATA%\Google\Chrome-Flow-Studio-2
REM   - Account 3 (acc3): Port 9225 | %LOCALAPPDATA%\Google\Chrome-Flow-Studio-3
REM
REM Benefits:
REM   * 3x true parallel throughput (images & Omni/Veo videos) at 0 LLM tokens
REM   * 3 separate Google accounts -> 3x credit pool & 0 cross-account rate-limit collisions
REM   * 3 separate Flow Projects -> 0% chance of cross-tab image/video download mix-ups
REM   * Sign into each Chrome profile ONCE; sessions persist permanently.
REM ============================================================================

set "CHROME_EXE=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME_EXE%" set "CHROME_EXE=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

set "URL1=%~1"
if "%URL1%"=="" set "URL1=https://flow.google.com/project/cc676596-0ffc-444c-9fe0-cb9e9a0fe113"
set "URL2=%~2"
if "%URL2%"=="" set "URL2=https://flow.google.com"
set "URL3=%~3"
if "%URL3%"=="" set "URL3=https://flow.google.com"

call :launch_one 9223 "%LOCALAPPDATA%\Google\Chrome-Flow-Studio" "%URL1%" acc1
call :launch_one 9224 "%LOCALAPPDATA%\Google\Chrome-Flow-Studio-2" "%URL2%" acc2
call :launch_one 9225 "%LOCALAPPDATA%\Google\Chrome-Flow-Studio-3" "%URL3%" acc3

echo.
echo [READY] 3-Account Chrome-Flow-Studio Pool launched (ports 9223, 9224, 9225).
echo   - Sign into Account 2 (port 9224) and Account 3 (port 9225) and open/create a Flow Project in each.
echo   - Then run: node scripts/flow_browser_zero_token.mjs --episode ^<ep_id^> --phase images --workers 3
endlocal
exit /b 0

:launch_one
set "P=%~1"
set "DIR=%~2"
set "U=%~3"
set "TAG=%~4"
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:%P%/json/version' -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] %TAG% already active on CDP port %P%.
    goto :eof
)
echo [LAUNCH] %TAG% on CDP port %P% (%DIR%)...
start "" "%CHROME_EXE%" --remote-debugging-port=%P% --user-data-dir="%DIR%" --no-first-run --no-default-browser-check "%U%"
goto :eof

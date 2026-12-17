@echo off
setlocal
REM ============================================================================
REM Scalable Multi-Account Isolated Chrome-Flow-Studio Pool Launcher (1..8 Accounts)
REM   Reads enabled non-manual_only profiles from config/studio.config.json
REM   (ports 9223..9230+, isolated --user-data-dir, anti-background-throttling).
REM
REM Examples:
REM   scripts\open_chrome_flow_pool.cmd
REM   scripts\open_chrome_flow_pool.cmd --tier pro --max 6
REM   scripts\open_chrome_flow_pool.cmd --only acc2,acc3,acc4
REM   scripts\open_chrome_flow_pool.cmd --dry-run
REM ============================================================================

node "%~dp0launch_flow_chrome_pool.mjs" %*
set "EXIT_CODE=%ERRORLEVEL%"
endlocal & exit /b %EXIT_CODE%

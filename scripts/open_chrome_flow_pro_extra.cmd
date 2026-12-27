@echo off
cd /d "%~dp0\.."
echo ========================================================================
echo  Mo 2 cua so Chrome-Flow-Studio rieng cho tai khoan PRO bo sung:
echo    - acc_pro4 (port 9230): %%LOCALAPPDATA%%\Google\Chrome-Flow-Studio-Pro4
echo    - acc_pro5 (port 9231): %%LOCALAPPDATA%%\Google\Chrome-Flow-Studio-Pro5
echo  Chi can dang nhap Google AI Pro va mo/tao 1 du an Google Flow!
echo ========================================================================
node scripts/launch_flow_chrome_pool.mjs --only acc_pro4,acc_pro5

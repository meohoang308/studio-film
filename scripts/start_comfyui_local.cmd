@echo off
setlocal
if "%COMFYUI_ROOT%"=="" set "COMFYUI_ROOT=E:\CK\ai-video-server\ComfyUI"
if "%COMFYUI_PY%"=="" set "COMFYUI_PY=E:\CK\ai-video-server\.venv\Scripts\python.exe"
set "COMFY_MAIN=%COMFYUI_ROOT%\main.py"

if not exist "%COMFY_MAIN%" (
  echo [ERROR] ComfyUI not found at "%COMFYUI_ROOT%".
  exit /b 1
)

if not exist "%COMFYUI_PY%" (
  echo [ERROR] ComfyUI venv not found at "%COMFYUI_PY%".
  exit /b 1
)

echo Starting Unified ComfyUI Local PA1 Wan 2.2 Server (SageAttention + LowVRAM + 64GB RAM)...
echo   Root: %COMFYUI_ROOT%
echo   API : http://127.0.0.1:8188
cd /d "%COMFYUI_ROOT%"
"%COMFYUI_PY%" "%COMFY_MAIN%" --listen 127.0.0.1 --port 8188 --use-sage-attention --lowvram --cache-ram 32 --preview-method none
endlocal

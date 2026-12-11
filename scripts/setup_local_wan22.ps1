param(
    [string]$InstallDir = "E:\AI-Tools\ComfyUI",
    [switch]$SkipModels,
    [switch]$OnlyI2V,
    [switch]$OnlyS2V,
    [switch]$SkipVieNeu,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$env:UV_HTTP_TIMEOUT = "300"
$env:UV_CONCURRENT_DOWNLOADS = "4"
$env:UV_LINK_MODE = "copy"

function Write-Section([string]$Title) {
    Write-Host ""
    Write-Host "=== $Title ===" -ForegroundColor Cyan
}

function Assert-Command([string]$Name) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $cmd) {
        throw "Required tool '$Name' was not found on PATH."
    }
    return $cmd.Source
}

function Invoke-Checked([string]$Exe, [string[]]$ArgList, [string]$Label) {
    Write-Host "-> $Label" -ForegroundColor Gray
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed ($LASTEXITCODE): $Label"
    }
}

function Download-HfFile([string]$Url, [string]$DestPath, [string]$Label) {
    $parent = Split-Path -Parent $DestPath
    if (-not (Test-Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    if (Test-Path $DestPath) {
        $sizeMb = [math]::Round(((Get-Item $DestPath).Length / 1MB), 1)
        if ($sizeMb -gt 10) {
            Write-Host "  [OK] Exists ($sizeMb MB): $Label" -ForegroundColor Green
            return
        }
    }
    Write-Host "  [DL] $Label -> $DestPath" -ForegroundColor Yellow
    & curl.exe -L -C - --fail --retry 3 --retry-delay 5 -o $DestPath $Url
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to download $Label from $Url"
    }
}

Write-Section "1. Preflight System Check (RTX A4000 8GB + 64GB RAM)"
$gitPath = Assert-Command "git"
$uvPath = Assert-Command "uv"
$curlPath = Assert-Command "curl.exe"
Write-Host "  git : $gitPath"
Write-Host "  uv  : $uvPath"
Write-Host "  curl: $curlPath"

if (Get-Command "nvidia-smi" -ErrorAction SilentlyContinue) {
    & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
} else {
    Write-Warning "nvidia-smi not found on PATH. CUDA GPU is required for Wan 2.2."
}

$driveLetter = $InstallDir.Substring(0, 1)
$psDrive = Get-PSDrive -Name $driveLetter -ErrorAction SilentlyContinue
if ($psDrive) {
    $freeGb = [math]::Round(($psDrive.Free / 1GB), 1)
    Write-Host "  Drive ${driveLetter}: free = ${freeGb} GB (Target: $InstallDir)"
    if ((-not $SkipModels) -and (-not $CheckOnly) -and ($freeGb -lt 45.0)) {
        throw "Need at least 45 GB free on ${driveLetter}: for ComfyUI + Wan 2.2 Q4_K_M models (currently ${freeGb} GB)."
    }
}

$modelsToFetch = @(
    @{
        Group = "shared"
        Role  = "Text Encoder (UMT5-XXL FP8)"
        Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"
        Rel   = "models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors"
    },
    @{
        Group = "shared"
        Role  = "VAE (Wan 2.1 16ch)"
        Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan_2.1_vae.safetensors"
        Rel   = "models\vae\wan_2.1_vae.safetensors"
    }
)

if (-not $OnlyS2V) {
    $modelsToFetch += @(
        @{
            Group = "i2v"
            Role  = "Wan 2.2 I2V-A14B HighNoise Q4_K_M"
            Url   = "https://huggingface.co/QuantStack/Wan2.2-I2V-A14B-GGUF/resolve/main/HighNoise/Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"
            Rel   = "models\unet\Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"
        },
        @{
            Group = "i2v"
            Role  = "Wan 2.2 I2V-A14B LowNoise Q4_K_M"
            Url   = "https://huggingface.co/QuantStack/Wan2.2-I2V-A14B-GGUF/resolve/main/LowNoise/Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"
            Rel   = "models\unet\Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"
        },
        @{
            Group = "i2v"
            Role  = "LightX2V 4-Step LoRA (I2V HighNoise)"
            Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"
            Rel   = "models\loras\wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors"
        },
        @{
            Group = "i2v"
            Role  = "LightX2V 4-Step LoRA (I2V LowNoise)"
            Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"
            Rel   = "models\loras\wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors"
        }
    )
}

if (-not $OnlyI2V) {
    $modelsToFetch += @(
        @{
            Group = "s2v"
            Role  = "Wan 2.2 S2V-14B Q4_K_M"
            Url   = "https://huggingface.co/QuantStack/Wan2.2-S2V-14B-GGUF/resolve/main/Wan2.2-S2V-14B-Q4_K_M.gguf"
            Rel   = "models\unet\Wan2.2-S2V-14B-Q4_K_M.gguf"
        },
        @{
            Group = "s2v"
            Role  = "LightX2V 4-Step LoRA (S2V)"
            Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors"
            Rel   = "models\loras\wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors"
        },
        @{
            Group = "s2v"
            Role  = "Audio Encoder (Wav2Vec2 FP16)"
            Url   = "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/audio_encoders/wav2vec2_large_english_fp16.safetensors"
            Rel   = "models\audio_encoders\wav2vec2_large_english_fp16.safetensors"
        }
    )
}

if ($CheckOnly) {
    Write-Section "2. CheckOnly Summary (No Changes Made)"
    Write-Host "  ComfyUI dir exists : $(Test-Path $InstallDir)"
    $ggufDir = Join-Path $InstallDir "custom_nodes\ComfyUI-GGUF"
    Write-Host "  ComfyUI-GGUF exists: $(Test-Path $ggufDir)"
    foreach ($m in $modelsToFetch) {
        $p = Join-Path $InstallDir $m.Rel
        $ok = Test-Path $p
        $tag = if ($ok) { "[OK]" } else { "[MISSING]" }
        Write-Host "  $tag $($m.Role) -> $p"
    }
    exit 0
}

Write-Section "2. Install ComfyUI & Isolated Python Environment"
$parentRoot = Split-Path -Parent $InstallDir
if (-not (Test-Path $parentRoot)) {
    New-Item -ItemType Directory -Path $parentRoot -Force | Out-Null
}

if (-not (Test-Path (Join-Path $InstallDir "main.py"))) {
    if (Test-Path $InstallDir) {
        Remove-Item -Path $InstallDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    Write-Host "-> Cloning ComfyUI (--depth 1 from Comfy-Org/ComfyUI)..." -ForegroundColor Gray
    & $gitPath clone --depth 1 --progress "https://github.com/Comfy-Org/ComfyUI.git" $InstallDir
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $InstallDir "main.py"))) {
        Write-Warning "git clone did not complete cleanly; downloading ComfyUI master archive via curl.exe..."
        if (Test-Path $InstallDir) {
            Remove-Item -Path $InstallDir -Recurse -Force -ErrorAction SilentlyContinue
        }
        $zipPath = Join-Path $parentRoot "ComfyUI-master.zip"
        $tmpExtract = Join-Path $parentRoot "_comfy_extract"
        if (Test-Path $tmpExtract) { Remove-Item -Path $tmpExtract -Recurse -Force }
        Invoke-Checked $curlPath @("-L", "-C", "-", "--fail", "--retry", "3", "-o", $zipPath, "https://github.com/Comfy-Org/ComfyUI/archive/refs/heads/master.zip") "Downloading ComfyUI ZIP"
        Expand-Archive -Path $zipPath -DestinationPath $tmpExtract -Force
        $innerDir = Get-ChildItem -Path $tmpExtract -Directory | Select-Object -First 1
        Move-Item -Path $innerDir.FullName -Destination $InstallDir
        Remove-Item -Path $tmpExtract -Recurse -Force -ErrorAction SilentlyContinue
        Remove-Item -Path $zipPath -Force -ErrorAction SilentlyContinue
    }
} else {
    Write-Host "  [OK] ComfyUI repo already present at $InstallDir" -ForegroundColor Green
}

$venvDir = Join-Path $InstallDir ".venv"
$venvPy = Join-Path $venvDir "Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Invoke-Checked $uvPath @("venv", $venvDir, "--python", "3.12") "Creating ComfyUI Python 3.12 venv"
} else {
    Write-Host "  [OK] ComfyUI venv already present" -ForegroundColor Green
}

$torchReady = $false
if (Test-Path $venvPy) {
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $venvPy -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('torch') else 1)" | Out-Null
    if ($LASTEXITCODE -eq 0) {
        & $venvPy -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $torchReady = $true
        }
    }
    $ErrorActionPreference = $prevEap
}
if (-not $torchReady) {
    Invoke-Checked $uvPath @(
        "pip", "install", "--python", $venvPy,
        "torch", "torchvision", "torchaudio",
        "--index-url", "https://download.pytorch.org/whl/cu126"
    ) "Installing PyTorch CUDA (cu126)"
} else {
    Write-Host "  [OK] PyTorch CUDA already ready in ComfyUI venv" -ForegroundColor Green
}

$comfyReq = Join-Path $InstallDir "requirements.txt"
$headlessReq = Join-Path $InstallDir "requirements_headless.txt"
$filteredLines = Get-Content $comfyReq | Where-Object {
    $trim = $_.Trim()
    $trim -and ($trim -notmatch '^(comfyui-workflow-templates|comfyui-embedded-docs|torch(\s|$|[=<>~])|torchvision(\s|$|[=<>~])|torchaudio(\s|$|[=<>~]))')
}
Set-Content -Path $headlessReq -Value $filteredLines -Encoding UTF8
Invoke-Checked $uvPath @("pip", "install", "--python", $venvPy, "-r", $headlessReq) "Installing ComfyUI headless requirements"
Invoke-Checked $uvPath @("pip", "install", "--python", $venvPy, "huggingface_hub[hf_xet]") "Installing huggingface_hub[hf_xet] multi-threaded downloader"

Write-Section "3. Install ComfyUI-GGUF Custom Node & Optional VieNeu-TTS"
$customNodesDir = Join-Path $InstallDir "custom_nodes"
if (-not (Test-Path $customNodesDir)) {
    New-Item -ItemType Directory -Path $customNodesDir -Force | Out-Null
}
$ggufNodeDir = Join-Path $customNodesDir "ComfyUI-GGUF"
if (-not (Test-Path $ggufNodeDir)) {
    Invoke-Checked $gitPath @("clone", "--depth", "1", "https://github.com/city96/ComfyUI-GGUF.git", $ggufNodeDir) "Cloning ComfyUI-GGUF (--depth 1)"
} else {
    Write-Host "  [OK] ComfyUI-GGUF already present" -ForegroundColor Green
}
$ggufReq = Join-Path $ggufNodeDir "requirements.txt"
if (Test-Path $ggufReq) {
    Invoke-Checked $uvPath @("pip", "install", "--python", $venvPy, "-r", $ggufReq) "Installing ComfyUI-GGUF requirements"
} else {
    Invoke-Checked $uvPath @("pip", "install", "--python", $venvPy, "gguf") "Installing gguf package"
}

if (-not $SkipVieNeu) {
    Write-Host "-> Installing VieNeu-TTS v3 Turbo (optional local 48kHz Vietnamese TTS)..." -ForegroundColor Gray
    & $uvPath pip install --python $venvPy vieneu
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "VieNeu-TTS install returned non-zero ($LASTEXITCODE); local_video_driver.py will automatically fall back to edge-tts."
    }
}

if (-not $SkipModels) {
    Write-Section "4. Download Wan 2.2 GGUF Q4_K_M + LightX2V Models (Multi-Threaded hf_xet + Resume)"
    $env:HF_XET_HIGH_PERFORMANCE = "1"
    $env:HF_HOME = Join-Path $InstallDir "_hf_cache"
    $dlScript = Join-Path $PSScriptRoot "download_wan22_models.py"
    $dlArgs = @($dlScript, "--install-dir", $InstallDir)
    if ($OnlyI2V) {
        $dlArgs += "--only-i2v"
    }
    if ($OnlyS2V) {
        $dlArgs += "--only-s2v"
    }
    Invoke-Checked $venvPy $dlArgs "Downloading Wan 2.2 models via hf_xet (chunk-resumable on E:\)"
} else {
    Write-Host ""
    Write-Host "Skipping model downloads (-SkipModels was set)." -ForegroundColor Yellow
}

Write-Section "Done!"
Write-Host "1. Start ComfyUI server : scripts\start_comfyui_local.cmd"
Write-Host "2. Check readiness      : uv run python scripts\local_video_driver.py --check-setup"
Write-Host "3. Switch to Local Wan  : uv run python scripts\studio_ctl.py switch-provider local-comfy-wan22"
Write-Host "4. Switch back to Omni  : uv run python scripts\studio_ctl.py switch-provider google-flow-cdp"

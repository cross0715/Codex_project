$ErrorActionPreference = "Continue"

$ProjectDir = "D:\AI_tools\index-tts"
$UvExe = "D:\AI_tools\python-user\Python312\Scripts\uv.exe"
$HostName = "127.0.0.1"
$Port = 17860
$Url = "http://${HostName}:$Port"
$LogDir = Join-Path $ProjectDir "logs"
$OutLog = Join-Path $LogDir "webui.out.log"
$ErrLog = Join-Path $LogDir "webui.err.log"

function Wait-ForUser {
    try {
        Write-Host ""
        Read-Host "Press Enter to close"
    } catch {
    }
}

function Get-ListenerInfo {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $conn) {
        return [pscustomobject]@{ Kind = "none"; ProcessId = $null; ProcessName = ""; Path = ""; CommandLine = "" }
    }

    $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
    $cmd = ""
    try {
        $cmd = (Get-CimInstance Win32_Process -Filter ("ProcessId = " + $conn.OwningProcess)).CommandLine
    } catch {
    }

    $contentLooksRight = $false
    try {
        $content = (Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2).Content
        $contentLooksRight = ($content -like "*IndexTTS2 WebUI*") -or ($content -like "*IndexTTS2*Speech Synthesis*")
    } catch {
    }

    $pathLooksRight = $proc -and $proc.Path -like "*\AI_tools\index-tts\*"
    $cmdLooksRight = ($cmd -like "*D:\AI_tools\index-tts*") -or ($cmd -like "*webui.py*--port 17860*")
    $kind = if ($contentLooksRight -or $pathLooksRight -or $cmdLooksRight) { "index" } else { "other" }

    return [pscustomobject]@{
        Kind = $kind
        ProcessId = $conn.OwningProcess
        ProcessName = if ($proc) { $proc.ProcessName } else { "" }
        Path = if ($proc) { $proc.Path } else { "" }
        CommandLine = $cmd
    }
}

function Show-LogTail {
    Write-Host ""
    Write-Host "Last lines from the error log:"
    Write-Host "------------------------------------------------------------"
    if (Test-Path -LiteralPath $ErrLog) {
        Get-Content -LiteralPath $ErrLog -Tail 80
    } else {
        Write-Host "No error log was created."
    }
    Write-Host "------------------------------------------------------------"
    Write-Host ""
    Write-Host "Full logs:"
    Write-Host "  $OutLog"
    Write-Host "  $ErrLog"
}

Write-Host "IndexTTS2 WebUI"
Write-Host "URL: $Url"
Write-Host ""

$requiredFiles = @(
    (Join-Path $ProjectDir "webui.py"),
    $UvExe,
    (Join-Path $ProjectDir "checkpoints\config.yaml"),
    (Join-Path $ProjectDir "checkpoints\gpt.pth"),
    (Join-Path $ProjectDir "checkpoints\s2mel.pth"),
    (Join-Path $ProjectDir "checkpoints\bpe.model"),
    (Join-Path $ProjectDir "checkpoints\wav2vec2bert_stats.pt")
)

$missing = $requiredFiles | Where-Object { -not (Test-Path -LiteralPath $_) }
if ($missing) {
    Write-Host "Required files are missing:"
    $missing | ForEach-Object { Write-Host "  $_" }
    Wait-ForUser
    exit 1
}

$listener = Get-ListenerInfo
if ($listener.Kind -eq "index") {
    Write-Host "IndexTTS2 WebUI is already running."
    Write-Host "Opening $Url"
    Start-Process $Url
    exit 0
}

if ($listener.Kind -eq "other") {
    Write-Host "Port $Port is already used by another program:"
    Write-Host "  Process: $($listener.ProcessId) $($listener.ProcessName)"
    Write-Host "Leaving it alone so HeyGem or other tools are not disturbed."
    Wait-ForUser
    exit 1
}

New-Item -ItemType Directory -Force -Path (Join-Path $ProjectDir "outputs") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProjectDir "outputs\tasks") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProjectDir "prompts") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProjectDir "gradio-temp") | Out-Null
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$env:UV_CACHE_DIR = "D:\AI_tools\uv-cache"
$env:UV_PYTHON_INSTALL_DIR = "D:\AI_tools\uv-python"
$env:UV_TOOL_DIR = "D:\AI_tools\uv-tools"
$env:UV_TOOL_BIN_DIR = "D:\AI_tools\uv-tools\bin"
$env:HF_HOME = "D:\AI_tools\hf-home"
$env:HF_XET_CACHE = "D:\AI_tools\hf-xet-cache"
$env:TORCH_HOME = "D:\AI_tools\torch-home"
$env:GRADIO_TEMP_DIR = Join-Path $ProjectDir "gradio-temp"

Set-Content -LiteralPath $OutLog -Value "[$(Get-Date)] Starting IndexTTS2 WebUI on $Url"
Set-Content -LiteralPath $ErrLog -Value "[$(Get-Date)] Error log for IndexTTS2 WebUI"

Write-Host "Starting IndexTTS2 service..."
Write-Host "Logs:"
Write-Host "  $OutLog"
Write-Host "  $ErrLog"
Write-Host ""

$process = Start-Process -FilePath $UvExe `
    -ArgumentList @("run", "webui.py", "--host", $HostName, "--port", [string]$Port, "--fp16") `
    -WorkingDirectory $ProjectDir `
    -RedirectStandardOutput $OutLog `
    -RedirectStandardError $ErrLog `
    -WindowStyle Hidden `
    -PassThru

Write-Host "Waiting for IndexTTS2 to finish loading. This can take a few minutes the first time."
for ($i = 1; $i -le 120; $i++) {
    $listener = Get-ListenerInfo
    if ($listener.Kind -eq "index") {
        Write-Host ""
        Write-Host "IndexTTS2 WebUI is ready."
        Start-Process $Url
        exit 0
    }

    if ($process.HasExited) {
        Write-Host ""
        Write-Host "IndexTTS2 stopped before the WebUI became ready."
        Show-LogTail
        Wait-ForUser
        exit 1
    }

    Write-Host -NoNewline "."
    Start-Sleep -Seconds 5
}

Write-Host ""
Write-Host "IndexTTS2 did not become ready within 10 minutes."
Show-LogTail
Wait-ForUser
exit 1

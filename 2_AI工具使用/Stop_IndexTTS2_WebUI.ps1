$ErrorActionPreference = "Continue"

$ProjectDir = "D:\AI_tools\index-tts"
$Port = 17860
$Url = "http://127.0.0.1:$Port"

function Wait-ForUser {
    try {
        Write-Host ""
        Read-Host "Press Enter to close"
    } catch {
    }
}

function Test-IsIndexTtsProcess {
    param(
        [int]$ProcessId,
        [string]$Path
    )

    $cmd = ""
    try {
        $cmd = (Get-CimInstance Win32_Process -Filter ("ProcessId = " + $ProcessId)).CommandLine
    } catch {
    }

    if ($Path -like "*\AI_tools\index-tts\*") { return $true }
    if ($cmd -like "*D:\AI_tools\index-tts*") { return $true }
    if ($cmd -like "*webui.py*--port 17860*") { return $true }
    return $false
}

function Test-PortLooksLikeIndexTts {
    try {
        $content = (Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2).Content
        return ($content -like "*IndexTTS2 WebUI*") -or ($content -like "*IndexTTS2*Speech Synthesis*")
    } catch {
        return $false
    }
}

Write-Host "Stopping IndexTTS2 WebUI on port $Port..."
Write-Host ""

$connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if (-not $connections) {
    Write-Host "IndexTTS2 WebUI is not running on port $Port."
    Wait-ForUser
    exit 0
}

$portLooksLikeIndex = Test-PortLooksLikeIndexTts
$stoppedAny = $false
$pids = $connections | Select-Object -ExpandProperty OwningProcess -Unique

foreach ($processId in $pids) {
    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
    if (-not $process) { continue }

    $isIndexTts = $portLooksLikeIndex -or (Test-IsIndexTtsProcess -ProcessId $processId -Path $process.Path)
    if ($isIndexTts) {
        Write-Host ("Stopping IndexTTS2 process {0} ({1})" -f $process.Id, $process.ProcessName)
        Stop-Process -Id $process.Id -Force
        $stoppedAny = $true
    } else {
        Write-Host ("Port {0} is used by another program: {1} ({2}). Leaving it alone." -f $Port, $process.Id, $process.ProcessName)
    }
}

Start-Sleep -Seconds 2

try {
    $related = Get-CimInstance Win32_Process | Where-Object {
        $_.ProcessId -ne $PID -and (
            $_.CommandLine -like "*D:\AI_tools\index-tts*" -or
            $_.CommandLine -like "*webui.py*--port 17860*"
        )
    }

    foreach ($item in $related) {
        $process = Get-Process -Id $item.ProcessId -ErrorAction SilentlyContinue
        if ($process) {
            Write-Host ("Stopping related IndexTTS2 process {0} ({1})" -f $process.Id, $process.ProcessName)
            Stop-Process -Id $process.Id -Force
            $stoppedAny = $true
        }
    }
} catch {
}

if (-not $stoppedAny) {
    Write-Host "No IndexTTS2 process was stopped."
}

Write-Host ""
Write-Host "Done."
Wait-ForUser

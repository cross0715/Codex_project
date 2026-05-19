$ErrorActionPreference = "Stop"

$AppDir = "D:\AIGC\AI數字人\heygem-win-50-cache\heygem-win-50"
$StartBat = Join-Path $AppDir "开始.bat"
$LauncherDir = "D:\AIGC\AI數字人\HeyGem一鍵啟動"
$CompactUiScript = Join-Path $LauncherDir "compact_ui_server.py"
$CompactUiUrl = "http://127.0.0.1:7871/"
$LockFile = Join-Path $AppDir "heygem-launcher.lock"
$TimeoutSeconds = 180

function Get-CandidateUrls {
    $urls = New-Object System.Collections.Generic.List[string]
    $urls.Add("http://127.0.0.1:7860/")
    $urls.Add("http://localhost:7860/")

    try {
        $addresses = [System.Net.Dns]::GetHostEntry($env:COMPUTERNAME).AddressList |
            Where-Object {
                $_.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork -and
                $_.IPAddressToString -notlike "127.*" -and
                $_.IPAddressToString -notlike "169.254.*"
            } |
            Select-Object -ExpandProperty IPAddressToString -Unique

        foreach ($address in $addresses) {
            $urls.Add("http://$address`:7860/")
        }
    }
    catch {
    }

    return $urls | Select-Object -Unique
}

function Test-HeyGemEndpoint {
    param([string] $BaseUrl)

    try {
        $configUrl = $BaseUrl.TrimEnd("/") + "/config"
        $response = Invoke-WebRequest -UseBasicParsing -Uri $configUrl -TimeoutSec 3
        $content = [string]$response.Content
        return (($response.StatusCode -eq 200) -and
            ($content -match "process_video") -and
            ($content -match "HeyGem"))
    }
    catch {
        return $false
    }
}

function Find-HeyGemUrl {
    foreach ($url in Get-CandidateUrls) {
        if (Test-HeyGemEndpoint -BaseUrl $url) {
            return $url
        }
    }

    return $null
}

function Wait-HeyGemReady {
    param([int] $Timeout)

    $deadline = (Get-Date).AddSeconds($Timeout)
    while ((Get-Date) -lt $deadline) {
        $readyUrl = Find-HeyGemUrl
        if ($readyUrl) {
            return $readyUrl
        }

        Write-Host -NoNewline "."
        Start-Sleep -Seconds 3
    }

    return $null
}

function Test-CompactUiReady {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri ($CompactUiUrl.TrimEnd("/") + "/health") -TimeoutSec 2
        return ($response.StatusCode -eq 200)
    }
    catch {
        return $false
    }
}

function Start-CompactUi {
    if (Test-CompactUiReady) {
        return $true
    }

    if (-not (Test-Path -LiteralPath $CompactUiScript)) {
        return $false
    }

    $python = Join-Path $AppDir "py39\python.exe"
    if (-not (Test-Path -LiteralPath $python)) {
        return $false
    }

    $command = 'cd /d "{0}" & "{1}" "{2}"' -f $LauncherDir, $python, $CompactUiScript
    Start-Process -FilePath $env:ComSpec -ArgumentList @("/c", $command) -WorkingDirectory $LauncherDir -WindowStyle Hidden

    $deadline = (Get-Date).AddSeconds(12)
    while ((Get-Date) -lt $deadline) {
        if (Test-CompactUiReady) {
            return $true
        }
        Start-Sleep -Milliseconds 500
    }

    return $false
}

if (-not (Test-Path -LiteralPath $AppDir)) {
    Write-Host "找不到 HeyGem 目录：$AppDir"
    Read-Host "按 Enter 关闭"
    exit 1
}

if (-not (Test-Path -LiteralPath $StartBat)) {
    Write-Host "找不到启动脚本：$StartBat"
    Read-Host "按 Enter 关闭"
    exit 1
}

$runningUrl = Find-HeyGemUrl
if ($runningUrl) {
    Write-Host "HeyGem 已经在运行：$runningUrl"
    if (Start-CompactUi) {
        Start-Process $CompactUiUrl
    }
    else {
        Start-Process $runningUrl
    }
    exit 0
}

$lockIsFresh = $false
if (Test-Path -LiteralPath $LockFile) {
    $lockAge = (Get-Date) - (Get-Item -LiteralPath $LockFile).LastWriteTime
    $lockIsFresh = ($lockAge.TotalMinutes -lt 5)
}

if (-not $lockIsFresh) {
    Set-Content -LiteralPath $LockFile -Value "Starting at $(Get-Date -Format s)" -Encoding UTF8

    Write-Host "正在启动 HeyGem 数字人服务..."
    $command = 'chcp 65001 >nul & cd /d "{0}" & call "{1}"' -f $AppDir, $StartBat
    Start-Process -FilePath $env:ComSpec -ArgumentList @("/k", $command) -WorkingDirectory $AppDir
}
else {
    Write-Host "检测到 HeyGem 正在启动，继续等待服务就绪..."
}

Write-Host "等待本地页面启动，通常需要 20-60 秒"
$readyUrl = Wait-HeyGemReady -Timeout $TimeoutSeconds
Write-Host ""

if ($readyUrl) {
    Remove-Item -LiteralPath $LockFile -ErrorAction SilentlyContinue
    Write-Host "HeyGem 已启动：$readyUrl"
    if (Start-CompactUi) {
        Start-Process $CompactUiUrl
    }
    else {
        Start-Process $readyUrl
    }
    exit 0
}

Write-Host "HeyGem 还没有在 $TimeoutSeconds 秒内启动完成。"
Write-Host "请看刚才打开的服务窗口里是否有报错。"
Read-Host "按 Enter 关闭"
exit 2

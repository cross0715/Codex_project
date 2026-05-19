$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Enable-GitTools {
  $gitCommand = Get-Command git -ErrorAction Stop
  $gitRoot = Split-Path -Parent (Split-Path -Parent $gitCommand.Source)
  $usrBin = Join-Path $gitRoot 'usr\bin'
  if ((Test-Path -LiteralPath $usrBin) -and ($env:PATH -notlike "*$usrBin*")) {
    $env:PATH = "$usrBin;$env:PATH"
  }
}

function Invoke-Git {
  param(
    [string]$Repo,
    [string[]]$GitArgs
  )
  & git -C $Repo @GitArgs
  if ($LASTEXITCODE -ne 0) {
    throw "Git command failed in ${Repo}: git $($GitArgs -join ' ')"
  }
}

function Has-Origin {
  param([string]$Repo)
  & git -C $Repo remote get-url origin *> $null
  return $LASTEXITCODE -eq 0
}

function Sync-Repo {
  param(
    [string]$Repo,
    [string]$Label,
    [string]$Message
  )

  Write-Host ""
  Write-Host "== $Label =="
  $status = & git -C $Repo status --porcelain
  if ($status) {
    Invoke-Git $Repo @('add', '-A')
    Invoke-Git $Repo @('commit', '-m', $Message)
  } else {
    Write-Host 'No local changes to commit.'
  }

  if (Has-Origin $Repo) {
    Invoke-Git $Repo @('push')
  } else {
    Write-Host 'No GitHub remote is set yet; skipped upload for this repo.'
  }
}

Enable-GitTools

$stamp = Get-Date -Format 'yyyy-MM-dd HH:mm'
$child = Join-Path $root '1_自媒體經營'

if (Test-Path -LiteralPath (Join-Path $child '.git')) {
  Sync-Repo $child '1_自媒體經營' "Update media project $stamp"
}

Sync-Repo $root 'Codex_project' "Update Codex_project $stamp"

Write-Host ""
Write-Host 'Upload sync finished.'


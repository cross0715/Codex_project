$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Get-GitRoot {
  $gitCommand = Get-Command git -ErrorAction Stop
  return Split-Path -Parent (Split-Path -Parent $gitCommand.Source)
}

function Convert-ToBashPath {
  param([string]$Path)
  $full = [System.IO.Path]::GetFullPath($Path)
  $drive = $full.Substring(0, 1).ToLowerInvariant()
  $rest = $full.Substring(2).Replace('\', '/')
  return "/$drive$rest"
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

function Invoke-GitBash {
  param(
    [string]$Repo,
    [string]$Command
  )
  $gitRoot = Get-GitRoot
  $bash = Join-Path $gitRoot 'usr\bin\bash.exe'
  if (-not (Test-Path -LiteralPath $bash)) {
    throw "Git Bash was not found at $bash"
  }
  $bashRepo = Convert-ToBashPath $Repo
  & $bash -lc "cd '$bashRepo' && $Command"
  if ($LASTEXITCODE -ne 0) {
    throw "Git Bash command failed in ${Repo}: $Command"
  }
}

function Has-Origin {
  param([string]$Repo)
  & git -C $Repo remote get-url origin *> $null
  return $LASTEXITCODE -eq 0
}

Write-Host '== Codex_project =='
if (Has-Origin $root) {
  Invoke-Git $root @('pull')
  Invoke-GitBash $root 'git submodule update --init --recursive'
} else {
  Write-Host 'No GitHub remote is set yet; skipped download.'
}

$child = Join-Path $root '1_自媒體經營'
if (Test-Path -LiteralPath (Join-Path $child '.git')) {
  Write-Host ""
  Write-Host '== 1_自媒體經營 =='
  Invoke-Git $child @('checkout', 'main')
  if (Has-Origin $child) {
    Invoke-Git $child @('pull')
  }
}

Write-Host ""
Write-Host 'Download sync finished.'


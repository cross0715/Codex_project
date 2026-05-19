param(
    [string]$Config = ".\config.toml"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Config)) {
    Copy-Item -LiteralPath ".\config.example.toml" -Destination $Config
    Write-Host "Created $Config from config.example.toml"
}

python -m offline_voice_ime --config $Config run

$ErrorActionPreference = "Stop"

python -m pip install -r .\requirements.txt

if (-not (Test-Path -LiteralPath ".\config.toml")) {
    Copy-Item -LiteralPath ".\config.example.toml" -Destination ".\config.toml"
    Write-Host "Created config.toml"
}

Write-Host "Install complete. Start with: .\run.ps1"

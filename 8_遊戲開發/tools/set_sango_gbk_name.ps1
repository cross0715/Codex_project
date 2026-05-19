param(
    [Parameter(Mandatory=$true)]
    [string]$Name
)

Add-Type -AssemblyName System.Windows.Forms

$gbk = [System.Text.Encoding]::GetEncoding(936)
$bytes = $gbk.GetBytes($Name)
$roundTrip = $gbk.GetString($bytes)

[System.Windows.Forms.Clipboard]::SetText($roundTrip)
Write-Output "Copied to clipboard: $roundTrip"

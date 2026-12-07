# Load the project .env into the current PowerShell session (for dbt and the Python scripts).
# Usage, from the repo root:   . .\tools\load_env.ps1
$envFile = Join-Path (Split-Path $PSScriptRoot -Parent) ".env"
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
        [Environment]::SetEnvironmentVariable($matches[1], $matches[2].Trim('"'), "Process")
    }
}
Write-Host "Loaded variables from $envFile"

<#
NutriSolve development environment diagnostic (read-only)
Usage:
  powershell -NoProfile -ExecutionPolicy Bypass -File .\Check-NutriSolve-Setup.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File .\Check-NutriSolve-Setup.ps1 -ProjectPath "C:\path\to\NutriSolve"
Checks installed commands, selected local service ports, HTTP health checks, and project file presence.
Does not install packages, start services, modify files, or read any .env values.
#>
param([string]$ProjectPath = "")
$ErrorActionPreference = 'Continue'
$results = New-Object System.Collections.Generic.List[object]
function Add-Check {
    param([string]$Area,[string]$Item,[string]$Result,[string]$Detail)
    $results.Add([pscustomobject]@{ Area=$Area; Check=$Item; Result=$Result; Detail=$Detail })
}
function Command-Check {
    param([string]$Area,[string]$Item,[string]$Command,[string[]]$Arguments=@('--version'))
    $cmd = Get-Command $Command -ErrorAction SilentlyContinue
    if (-not $cmd) { Add-Check $Area $Item 'NOT FOUND' "'$Command' not found on PATH"; return }
    $detail = $cmd.Source
    try {
        $output = & $Command @Arguments 2>&1 | Out-String
        $first = ($output -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -First 1)
        if ($LASTEXITCODE -eq 0 -and $first) { $detail = $first.Trim() }
    } catch { }
    Add-Check $Area $Item 'FOUND' $detail
}
function File-Check {
    param([string]$Area,[string]$RelativePath,[string]$Purpose)
    $full = Join-Path $ProjectPath $RelativePath
    if (Test-Path -LiteralPath $full) { Add-Check $Area $RelativePath 'FOUND' $Purpose }
    else { Add-Check $Area $RelativePath 'NOT FOUND' $Purpose }
}
function Port-Check {
    param([string]$Item,[int]$Port)
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $async = $client.BeginConnect('127.0.0.1',$Port,$null,$null)
        $open = $async.AsyncWaitHandle.WaitOne(700,$false)
        if ($open) { try { $client.EndConnect($async) } catch { $open = $false } }
        $client.Close()
        if ($open) { Add-Check 'Local services' $Item 'LISTENING' "127.0.0.1:$Port" }
        else { Add-Check 'Local services' $Item 'NOT RUNNING' "127.0.0.1:$Port" }
    } catch { Add-Check 'Local services' $Item 'NOT RUNNING' "127.0.0.1:$Port" }
}
function Http-Check {
    param([string]$Item,[string]$Url)
    try {
        $response = Invoke-WebRequest -Uri $Url -Method Get -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
        Add-Check 'App endpoints' $Item 'REACHABLE' "$Url (HTTP $([int]$response.StatusCode))"
    } catch { Add-Check 'App endpoints' $Item 'NOT REACHABLE' $Url }
}
Write-Host "`nNutriSolve | Read-only Windows setup assessment" -ForegroundColor Cyan
Write-Host 'These checks reflect this computer only. An installed tool may be missing from PATH.'
Command-Check 'Core tools' 'Visual Studio Code CLI' 'code' @('--version')
Command-Check 'Core tools' 'Git' 'git'
Command-Check 'Core tools' 'Node.js' 'node'
Command-Check 'Core tools' 'npm' 'npm'
Command-Check 'Core tools' 'Python launcher' 'py' @('-3.12','--version')
Command-Check 'Core tools' 'Python command' 'python'
Command-Check 'Core tools' 'uv package manager (optional)' 'uv'
Command-Check 'Optional tools' 'Docker' 'docker'
Command-Check 'Optional tools' 'Docker Compose' 'docker' @('compose','version')
Command-Check 'Optional tools' 'WSL' 'wsl' @('--status')
Command-Check 'Database tools' 'PostgreSQL psql' 'psql'
Command-Check 'Database tools' 'PostgreSQL pg_isready' 'pg_isready' @('--version')
Command-Check 'Optional tools' 'GitHub CLI' 'gh'
Command-Check 'Optional tools' 'Postman CLI (if installed)' 'postman'
Port-Check 'Vite frontend :5173' 5173
Port-Check 'FastAPI backend :8000' 8000
Port-Check 'Portable PostgreSQL :55432' 55432
Port-Check 'Default PostgreSQL :5432' 5432
Http-Check 'FastAPI /health' 'http://127.0.0.1:8000/health'
Http-Check 'FastAPI /health/db' 'http://127.0.0.1:8000/health/db'
Http-Check 'Vue frontend' 'http://127.0.0.1:5173/'
if ($ProjectPath) {
    if (Test-Path -LiteralPath $ProjectPath -PathType Container) {
        $ProjectPath = (Resolve-Path -LiteralPath $ProjectPath).Path
        File-Check 'Project files' 'README.md' 'Setup documentation'
        File-Check 'Project files' '.gitignore' 'Exclude secrets, dependencies and local data'
        File-Check 'Project files' 'Start-NutriSolve.cmd' 'Windows startup launcher'
        File-Check 'Project files' 'Start-Postgres.cmd' 'Local database launcher'
        File-Check 'Project files' '.git' 'Git repository folder'
        File-Check 'Backend' 'backend\main.py' 'FastAPI application entry point'
        File-Check 'Backend' 'backend\requirements.txt' 'Python dependency list'
        File-Check 'Backend' 'backend\.env.example' 'Safe configuration template (values not read)'
        File-Check 'Backend' 'backend\.venv\Scripts\python.exe' 'Project Python environment'
        File-Check 'Backend' 'backend\demo_profile.py' 'Synthetic database demo'
        File-Check 'Frontend' 'frontend\package.json' 'Frontend scripts/dependencies'
        File-Check 'Frontend' 'frontend\package-lock.json' 'npm lockfile'
        File-Check 'Frontend' 'frontend\src' 'Vue source folder'
        File-Check 'Frontend' 'frontend\node_modules' 'Installed frontend dependencies'
        File-Check 'Testing' 'backend\tests' 'Conventional Python tests folder'
        File-Check 'Testing' 'frontend\tests' 'Conventional frontend tests folder'
        File-Check 'Testing' '.github\workflows' 'GitHub CI workflow folder'
        # This checker deliberately does not inspect .env contents, private database files, or medical records.
    } else {
        Add-Check 'Project files' 'Project folder' 'NOT FOUND' "Specified ProjectPath does not exist: $ProjectPath"
    }
} else { Add-Check 'Project files' 'Project source inspection' 'SKIPPED' 'Provide -ProjectPath for source file checks' }
Write-Host "`nRESULTS`n" -ForegroundColor Cyan
$results | Format-Table -AutoSize -Wrap | Out-Host
$counts = $results | Group-Object Result | Sort-Object Name
Write-Host 'Summary (detection only; not proof of working functionality):' -ForegroundColor Cyan
$counts | ForEach-Object { Write-Host ('  {0}: {1}' -f $_.Name,$_.Count) }
Write-Host "`nTo save results without editing project files, run:" -ForegroundColor Yellow
Write-Host '  powershell -NoProfile -ExecutionPolicy Bypass -File .\Check-NutriSolve-Setup.ps1 -ProjectPath "C:\path\to\NutriSolve" > NutriSolve-Setup-Report.txt'
Write-Host 'Avoid sending .env contents, passwords, tokens or real patient data.' -ForegroundColor Yellow

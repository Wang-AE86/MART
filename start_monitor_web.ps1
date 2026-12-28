$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv/Scripts/python.exe"
$Results = Join-Path $Root "results"
$PidFile = Join-Path $Results "monitor_web.pid"
$Url = "http://127.0.0.1:8765/"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "找不到 Python 環境：$Python"
}
if (-not (Test-Path -LiteralPath $Results)) {
    New-Item -ItemType Directory -Path $Results | Out-Null
}

$Existing = @(
    Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'monitor_web\.py' }
)

if ($Existing.Count -eq 0) {
    $ServerOut = Join-Path $Results "monitor_web_server.log"
    $ServerErr = Join-Path $Results "monitor_web_server_error.log"
    $Process = Start-Process -FilePath $Python `
        -ArgumentList @("-u", (Join-Path $Root "monitor_web.py")) `
        -WorkingDirectory $Root `
        -RedirectStandardOutput $ServerOut `
        -RedirectStandardError $ServerErr `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath $PidFile -Value $Process.Id -Encoding ascii
}

$Ready = $false
for ($attempt = 0; $attempt -lt 15; $attempt++) {
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $Ready = $true; break }
    }
    catch { Start-Sleep -Seconds 1 }
}
if (-not $Ready) {
    throw "監測網頁服務未能啟動。請查看 results\monitor_web_server_error.log。"
}

Start-Process $Url
Write-Host "MART 即時監測網頁已開啟：$Url"
Write-Host "停止本機服務：.\stop_monitor_web.ps1"

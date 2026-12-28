$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $Root "results/monitor_web.pid"

if (-not (Test-Path -LiteralPath $PidFile)) {
    Write-Host "沒有由 start_monitor_web.ps1 啟動的網頁服務。"
    exit 0
}

$ServerId = [int](Get-Content -LiteralPath $PidFile -Raw).Trim()
$Server = Get-CimInstance Win32_Process -Filter "ProcessId=$ServerId" -ErrorAction SilentlyContinue
if ($null -ne $Server -and $Server.CommandLine -match 'monitor_web\.py') {
    Stop-Process -Id $ServerId -Force
    Write-Host "已停止 MART 網頁監測服務。"
}
else {
    Write-Host "網頁監測服務已停止。"
}
Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue

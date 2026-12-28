param(
    [ValidateRange(1, 300)]
    [int]$RefreshSeconds = 5,
    [switch]$Once,
    [switch]$Json
)

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Results = Join-Path $Root "results"
$ExpectedName = "prediction_error_init_18_global_15h_samples_16.npy"
$Datasets = @(
    @{ Key = "ct_dma"; Label = "Area 1" },
    @{ Key = "ct_new_dma"; Label = "Area 2" }
)
# Time model for an end-to-end estimate: Area 1 stopped after 42 epochs;
# Area 2 is projected at 42 epochs. Evaluation time is based on measured batch rates.
$ExpectedEpochs = 42.0
$AreaWorkMinutes = @{
    ct_dma = @{ Training = 103.0; Evaluation = 40.5 }
    ct_new_dma = @{ Training = 546.0; Evaluation = 218.0 }
}

function Read-SharedTail([string]$Path, [int]$MaxBytes = 131072) {
    if (-not (Test-Path -LiteralPath $Path)) { return "" }
    $stream = $null
    try {
        $stream = [System.IO.File]::Open(
            $Path,
            [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read,
            [System.IO.FileShare]::ReadWrite
        )
        $start = [Math]::Max(0, $stream.Length - $MaxBytes)
        $stream.Position = $start
        $buffer = [byte[]]::new([int]($stream.Length - $start))
        $read = $stream.Read($buffer, 0, $buffer.Length)
        return [System.Text.Encoding]::UTF8.GetString($buffer, 0, $read)
    }
    catch { return "" }
    finally { if ($null -ne $stream) { $stream.Dispose() } }
}

function Get-LastProgress([string]$Path) {
    $text = Read-SharedTail $Path
    $last = $null
    foreach ($line in ($text -split "[`r`n]+")) {
        if ($line -match '(?<done>\d+)\s*/\s*(?<total>\d+)\s*\[(?<timing>[^\]]+)\]') {
            $doneCount = [int]$Matches.done
            $totalCount = [int]$Matches.total
            $timingText = $Matches.timing.Trim()
            $epochNumber = if ($line -match 'epoch\s+(?<epoch>\d+)') { [int]$Matches.epoch } else { $null }
            $remaining = $timingText
            if ($remaining -match '<(?<remaining>[^,]+)') { $remaining = $Matches.remaining.Trim() }
            $last = [pscustomobject]@{
                Line = $line
                Done = $doneCount
                Total = $totalCount
                Remaining = $remaining
                Epoch = $epochNumber
            }
        }
    }
    return $last
}

function Get-LatestTrainerLog([string]$Directory) {
    if (-not (Test-Path -LiteralPath $Directory)) { return $null }
    return Get-ChildItem -LiteralPath $Directory -Filter "log*.log" -File -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
}

function Get-ExperimentSnapshot {
    $pythonProcesses = @(
        Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -match 'MART\.py' }
    )
    $prepProcesses = @(
        Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -match 'prepare_data\.py' }
    )

    $activeDataset = $null
    $activeSince = $null
    if ($pythonProcesses.Count -gt 0) {
        $activeSince = ($pythonProcesses | Sort-Object CreationDate -Descending | Select-Object -First 1).CreationDate
        $recentConsole = foreach ($item in $Datasets) {
            $path = Join-Path $Results ("run_" + $item.Key + "_console.log")
            if ((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTime -ge $activeSince) {
                [pscustomobject]@{ Key = $item.Key; LastWriteTime = (Get-Item -LiteralPath $path).LastWriteTime }
            }
        }
        $activeDataset = $recentConsole | Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty Key
    }

    $areas = foreach ($item in $Datasets) {
        $dir = Join-Path $Results ($item.Key + "_DisLoss_True_precise_False_bias_False_AssLoss_True")
        $console = Join-Path $Results ("run_" + $item.Key + "_console.log")
        $prediction = Join-Path $dir $ExpectedName
        $trainerLog = Get-LatestTrainerLog $dir
        $progress = Get-LastProgress $console
        $state = "尚未開始"
        $detail = "等待執行"
        $loss = $null
        $bestEpoch = $null
        $trainerText = ""
        $trainingFinished = $false
        $workMinutes = 0.0
        $phasePercent = 0.0

        if ($null -ne $trainerLog) {
            $trainerText = Read-SharedTail $trainerLog.FullName 32768
            $validMatches = [regex]::Matches($trainerText, 'Valid, epoch\s+(?<epoch>\d+), loss\s+(?<loss>[0-9.]+)')
            if ($validMatches.Count -gt 0) {
                $lastValid = $validMatches[$validMatches.Count - 1]
                $loss = $lastValid.Groups['loss'].Value
                $detail = "最近驗證：epoch $($lastValid.Groups['epoch'].Value)，loss $loss"
            }
            $bestMatches = [regex]::Matches($trainerText, 'Best epoch:\s*(?<epoch>\d+)')
            if ($bestMatches.Count -gt 0) { $bestEpoch = $bestMatches[$bestMatches.Count - 1].Groups['epoch'].Value }
            $trainingFinished = $trainerText -match 'Last epoch:' -or $trainerText -match 'after 10 epochs'
        }

        if (Test-Path -LiteralPath $prediction) {
            $state = "已完成"
            $detail = "15 小時評估檔已產生"
            $workMinutes = $AreaWorkMinutes[$item.Key].Training + $AreaWorkMinutes[$item.Key].Evaluation
            $phasePercent = 100.0
        }
        elseif ($pythonProcesses.Count -gt 0 -and $activeDataset -eq $item.Key) {
            if ($null -ne $progress -and $null -ne $progress.Epoch) {
                $percent = [Math]::Round(100 * $progress.Done / [Math]::Max(1, $progress.Total), 1)
                $phasePercent = $percent
                $state = "訓練中"
                $detail = "epoch $($progress.Epoch)/100；batch $($progress.Done)/$($progress.Total)（$percent%）；本 epoch 預估剩餘 $($progress.Remaining)"
                $epochsDone = [Math]::Max(0, ($progress.Epoch - 1) + ($progress.Done / [Math]::Max(1, $progress.Total)))
                $workMinutes = $AreaWorkMinutes[$item.Key].Training * [Math]::Min(1.0, $epochsDone / $ExpectedEpochs)
            }
            elseif ($null -ne $progress) {
                $percent = [Math]::Round(100 * $progress.Done / [Math]::Max(1, $progress.Total), 1)
                $phasePercent = $percent
                $state = "評估中"
                $detail = "測試 batch $($progress.Done)/$($progress.Total)（$percent%）；預估剩餘 $($progress.Remaining)"
                $workMinutes = $AreaWorkMinutes[$item.Key].Training +
                    ($AreaWorkMinutes[$item.Key].Evaluation * $progress.Done / [Math]::Max(1, $progress.Total))
            }
            else {
                $state = "啟動／載入資料中"
                $detail = "MART.py 正在執行，等待第一筆進度輸出"
                if ($trainingFinished) { $workMinutes = $AreaWorkMinutes[$item.Key].Training }
            }
        }
        elseif ($prepProcesses.Count -gt 0 -and $item.Key -eq "ct_new_dma") {
            $state = "資料整理中"
            $detail = "正在合併 Area 2 訓練資料"
        }
        elseif ($null -ne $progress -or $null -ne $trainerLog) {
            $state = "目前未執行"
            if ($null -ne $progress -and $null -ne $progress.Epoch) {
                $percent = [Math]::Round(100 * $progress.Done / [Math]::Max(1, $progress.Total), 1)
                $phasePercent = $percent
                $detail = "最後記錄：epoch $($progress.Epoch)，batch $($progress.Done)/$($progress.Total)（$percent%）"
                if ($null -ne $loss) { $detail += "；最近驗證 loss $loss" }
                $epochsDone = [Math]::Max(0, ($progress.Epoch - 1) + ($progress.Done / [Math]::Max(1, $progress.Total)))
                $workMinutes = $AreaWorkMinutes[$item.Key].Training * [Math]::Min(1.0, $epochsDone / $ExpectedEpochs)
            }
            elseif ($trainingFinished) {
                $workMinutes = $AreaWorkMinutes[$item.Key].Training
            }
            elseif ($null -ne $loss) {
                $validMatches = [regex]::Matches($trainerText, 'Valid, epoch\s+(?<epoch>\d+), loss\s+(?<loss>[0-9.]+)')
                $lastValidEpoch = [double]$validMatches[$validMatches.Count - 1].Groups['epoch'].Value
                $workMinutes = $AreaWorkMinutes[$item.Key].Training * [Math]::Min(1.0, $lastValidEpoch / $ExpectedEpochs)
            }
        }

        [pscustomobject]@{
            Label = $item.Label
            Key = $item.Key
            State = $state
            Detail = $detail
            BestEpoch = $bestEpoch
            WorkMinutes = $workMinutes
            PhasePercent = $phasePercent
        }
    }

    $totalMinutes = 0.0
    foreach ($item in $Datasets) {
        $totalMinutes += $AreaWorkMinutes[$item.Key].Training + $AreaWorkMinutes[$item.Key].Evaluation
    }
    $workedMinutes = ($areas | Measure-Object -Property WorkMinutes -Sum).Sum
    $allComplete = @($areas | Where-Object { $_.State -ne "已完成" }).Count -eq 0
    $overallPercent = if ($allComplete) { 100.0 } else { [Math]::Min(99.5, 100.0 * $workedMinutes / $totalMinutes) }

    $gpu = $null
    if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
        $gpuLine = & nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits 2>$null
        if ($LASTEXITCODE -eq 0 -and $gpuLine) {
            $gpuParts = @($gpuLine.Trim() -split ',\s*')
            if ($gpuParts.Count -ge 3) {
                $gpu = [pscustomobject]@{
                    UtilizationPercent = [int]$gpuParts[0]
                    MemoryUsedMB = [int]$gpuParts[1]
                    MemoryTotalMB = [int]$gpuParts[2]
                }
            }
        }
    }

    $comparison = Join-Path $Root "reproduction_comparison.csv"
    $resultRows = @()
    if (Test-Path -LiteralPath $comparison) { $resultRows = @(Import-Csv -LiteralPath $comparison) }

    return [pscustomobject]@{
        Areas = @($areas)
        TrainingActive = ($pythonProcesses.Count -gt 0)
        PreparingData = ($prepProcesses.Count -gt 0)
        OverallPercent = $overallPercent
        WorkedMinutes = $workedMinutes
        TotalMinutes = $totalMinutes
        AllComplete = $allComplete
        Gpu = $gpu
        Results = $resultRows
        Timestamp = (Get-Date).ToString("o")
    }
}

if ($Json) {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    Get-ExperimentSnapshot | ConvertTo-Json -Depth 6 -Compress
    return
}

do {
    if (-not $Once) { Clear-Host }
    $snapshot = Get-ExperimentSnapshot
    Write-Host "MART 論文重現即時監測" -ForegroundColor Cyan
    Write-Host ("更新時間：{0}    刷新間隔：{1} 秒" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $RefreshSeconds)
    $progressLabel = if ($snapshot.AllComplete) { "已完成" } else { "進度估算" }
    Write-Host ("整體{0}：{1:N1}%  （預估工作量 {2:N0}/{3:N0} 分鐘；預估總工時 {4:N1} 小時）" -f $progressLabel, $snapshot.OverallPercent, $snapshot.WorkedMinutes, $snapshot.TotalMinutes, ($snapshot.TotalMinutes / 60.0)) -ForegroundColor Cyan
    Write-Host "百分比依預估早停 42 epochs 與評估速度換算；實際總訓練輪數會令估算浮動。"
    Write-Host ""

    foreach ($area in $snapshot.Areas) {
        $color = switch ($area.State) {
            "已完成" { "Green" }
            "訓練中" { "Yellow" }
            "評估中" { "Yellow" }
            "資料整理中" { "Yellow" }
            "啟動／載入資料中" { "Yellow" }
            default { "Gray" }
        }
        Write-Host ("[{0}] {1}" -f $area.Label, $area.State) -ForegroundColor $color
        Write-Host ("  {0}" -f $area.Detail)
        if ($null -ne $area.BestEpoch) { Write-Host ("  目前最佳 epoch：{0}" -f $area.BestEpoch) }
    }

    $comparison = Join-Path $Root "reproduction_comparison.csv"
    if (Test-Path -LiteralPath $comparison) {
        Write-Host ""
        Write-Host "Haversine 結果（km）："
        Import-Csv -LiteralPath $comparison | ForEach-Object {
            $label = if ($_.dataset -eq "ct_dma") { "Area 1" } else { "Area 2" }
            Write-Host ("  {0} / {1}h：論文 {2}，目前 {3}，差異 {4}" -f $label, $_.hours, $_.paper_haversine_km, $_.reproduced_haversine_km, $_.absolute_difference_km)
        }
    }

    if ($null -ne $snapshot.Gpu) {
        Write-Host ("`nGPU 利用率 / 顯存：{0}% / {1} / {2} MB" -f $snapshot.Gpu.UtilizationPercent, $snapshot.Gpu.MemoryUsedMB, $snapshot.Gpu.MemoryTotalMB)
    }

    if (-not $snapshot.TrainingActive -and -not $snapshot.PreparingData) {
        Write-Host "`n目前沒有訓練程序；畫面顯示的是日誌最後記錄。" -ForegroundColor DarkGray
    }
    if (-not $Once) {
        Write-Host "`n按 Ctrl+C 結束監測。" -ForegroundColor DarkGray
        Start-Sleep -Seconds $RefreshSeconds
    }
} while (-not $Once)

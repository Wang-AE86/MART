$ErrorActionPreference = "Stop"
$env:MPLBACKEND = "Agg"
$Python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Create the environment first with setup_reproduction.ps1"
}

Push-Location $PSScriptRoot
try {
    & $Python (Join-Path $PSScriptRoot "prepare_data.py")
    if ($LASTEXITCODE -ne 0) { throw "Area 2 data preparation failed" }

    $Variants = @(
        @{ Name = "without_improvement"; DisLoss = "0"; AssLoss = "0" },
        @{ Name = "only_disloss"; DisLoss = "1"; AssLoss = "0" },
        @{ Name = "only_assloss"; DisLoss = "0"; AssLoss = "1" }
    )
    foreach ($Dataset in @("ct_dma", "ct_new_dma")) {
        foreach ($Variant in $Variants) {
            Write-Host "Starting $($Variant.Name) ablation for $Dataset"
            $env:MART_DATASET = $Dataset
            $env:MART_HOURS = "15"
            $env:MART_RETRAIN = "1"
            $env:MART_DISLOSS = $Variant.DisLoss
            $env:MART_ASSLOSS = $Variant.AssLoss
            $RunLog = Join-Path $PSScriptRoot (
                "results/run_" + $Dataset + "_" + $Variant.Name + "_console.log"
            )
            & $Python (Join-Path $PSScriptRoot "MART.py") *>> $RunLog
            if ($LASTEXITCODE -ne 0) {
                throw "Ablation run failed for $Dataset / $($Variant.Name)"
            }
        }
    }

    & $Python (Join-Path $PSScriptRoot "summarize_ablations.py")
    if ($LASTEXITCODE -ne 0) { throw "Ablation summarization failed" }
}
finally {
    Pop-Location
}

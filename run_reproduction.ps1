$ErrorActionPreference = "Stop"
$env:MPLBACKEND = "Agg"
$Python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Create the environment first with: uv venv --python 3.11 .venv"
}

Push-Location $PSScriptRoot
try {
    & $Python (Join-Path $PSScriptRoot "prepare_data.py")
    if ($LASTEXITCODE -ne 0) { throw "Area 2 data preparation failed" }

    foreach ($Dataset in @("ct_dma", "ct_new_dma")) {
        $ResultDirectory = Join-Path $PSScriptRoot ("results/" + $Dataset + "_DisLoss_True_precise_False_bias_False_AssLoss_True")
        $PredictionFile = Join-Path $ResultDirectory "prediction_error_init_18_global_15h_samples_16.npy"
        if (Test-Path -LiteralPath $PredictionFile) {
            Write-Host "Skipping $Dataset because its 15-hour evaluation already exists"
            continue
        }

        Write-Host "Starting MART training and 15-hour evaluation for $Dataset"
        $env:MART_DATASET = $Dataset
        $env:MART_HOURS = "15"
        $env:MART_RETRAIN = "1"
        $env:MART_DISLOSS = "1"
        $env:MART_ASSLOSS = "1"
        $RunLog = Join-Path $PSScriptRoot ("results/run_" + $Dataset + "_console.log")
        & $Python (Join-Path $PSScriptRoot "MART.py") *>> $RunLog
        if ($LASTEXITCODE -ne 0) { throw "MART run failed for $Dataset" }
    }

    & $Python (Join-Path $PSScriptRoot "summarize_results.py")
    if ($LASTEXITCODE -ne 0) { throw "Result summarization failed" }
}
finally {
    Pop-Location
}

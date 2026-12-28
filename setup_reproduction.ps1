$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    uv venv --python 3.11 .venv
    $Python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
    uv pip install --python $Python torch==2.16.0+cu132 --index-url https://download.pytorch.org/whl/cu132
    if ($LASTEXITCODE -ne 0) { throw "PyTorch installation failed" }
    uv pip install --python $Python numpy==2.4.6 matplotlib==3.11.2 pillow==13.0.0 tqdm==4.70.2 selenium==4.55.0 pyproj==3.7.2
    if ($LASTEXITCODE -ne 0) { throw "MART dependencies installation failed" }
}
finally {
    Pop-Location
}

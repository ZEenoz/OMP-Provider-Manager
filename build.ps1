param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
Set-Location -LiteralPath $projectRoot

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found in PATH. Install Python 3.10+ and try again."
}

if ($Clean) {
    Remove-Item -LiteralPath (Join-Path $projectRoot "build") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $projectRoot "dist") -Recurse -Force -ErrorAction SilentlyContinue
}

python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw "Runtime dependency installation failed."
}

python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) {
    throw "Development/build dependency installation failed."
}

python -m PyInstaller --noconfirm --clean --onefile --windowed --icon "assets/icon.ico" --add-data "omp_manager/assets;omp_manager/assets" --add-data "assets;assets" --collect-all customtkinter --name OMPProviderManager main.py
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

Write-Host "Build complete: $projectRoot\dist\OMPProviderManager.exe"

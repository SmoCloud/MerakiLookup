$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# Platform-specific build directory structure
$buildDir = Join-Path $PSScriptRoot "build\windows"
$environmentPath = Join-Path $buildDir ".venv"
$pythonPath = Join-Path $environmentPath "Scripts\python.exe"
$distPath = Join-Path $buildDir "dist"

# Create build directory if it doesn't exist
if (-not (Test-Path $buildDir)) {
    New-Item -ItemType Directory -Path $buildDir | Out-Null
}

if (-not (Test-Path $pythonPath)) {
    Write-Host "Creating build virtual environment at $environmentPath..."
    python -m venv $environmentPath
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the build environment."
    }
}

Write-Host "Upgrading pip..."
& $pythonPath -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Could not upgrade pip in the build environment."
}

Write-Host "Installing build requirements..."
& $pythonPath -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) {
    throw "Could not install the build requirements."
}

$buildWorkPath = Join-Path $env:TEMP "MerakiLookup-PyInstaller-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $buildWorkPath | Out-Null

Write-Host "Building MerakiLookup.exe..."
& $pythonPath -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --console `
    --name MerakiLookup `
    --workpath $buildWorkPath `
    --specpath $buildWorkPath `
    --distpath $distPath `
    --collect-all meraki `
    --collect-all keyring `
    --copy-metadata keyring `
    meraki_lookup.py
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed to build MerakiLookup.exe. Temporary build files were left at $buildWorkPath"
}

Remove-Item -LiteralPath $buildWorkPath -Recurse -Force
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "✅ Build complete: $distPath\MerakiLookup.exe" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

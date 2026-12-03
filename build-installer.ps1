$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$compilerPath = (Get-Command "ISCC.exe" -ErrorAction SilentlyContinue).Source
if (-not $compilerPath) {
    $candidatePaths = @(
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    foreach ($candidate in $candidatePaths) {
        if (Test-Path $candidate) {
            $compilerPath = $candidate
            break
        }
    }
}

if (-not $compilerPath) {
    throw "Inno Setup 6 or 7 was not found. Install Inno Setup from https://jrsoftware.org/isinfo.php and run this script again."
}

if (-not (Test-Path ".\build\windows\dist\MerakiLookup.exe" -PathType Leaf)) {
    throw "build\windows\dist\MerakiLookup.exe is missing. Build the application first with .\build.ps1."
}

& $compilerPath ".\installer.iss"
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup failed to build the installer."
}

Write-Host "Installer created: $(Join-Path $PSScriptRoot 'dist\MerakiLookup-Setup.exe')"

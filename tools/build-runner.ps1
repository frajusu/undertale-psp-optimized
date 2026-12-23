<#
.SYNOPSIS
    Build the PSP runner (EBOOT.PBP / DATA.PSP) from the patched Butterscotch source.

.DESCRIPTION
    Requires pspdev, CMake and Ninja. On Windows the pspdev toolchain is MSYS2-based but
    the compilers are ordinary .exe files, so the build works from PowerShell.

.EXAMPLE
    .\build-runner.ps1 -SourceDir ".\butterscotch-psp-source" -PspDev "C:\pspdev"
#>
param(
    [string]$SourceDir = ".",
    [string]$BuildDir = "build-psp",
    [string]$PspDev = $env:PSPDEV
)

$ErrorActionPreference = "Stop"

if (-not $PspDev) {
    throw "Set PSPDEV to your pspdev folder (for example C:\pspdev) or pass -PspDev."
}
if (-not (Test-Path "$PspDev\bin\psp-gcc.exe")) {
    throw "psp-gcc not found in $PspDev\bin"
}
$SourceDir = (Resolve-Path $SourceDir).Path
if (-not (Test-Path "$SourceDir\CMakeLists.txt")) {
    throw "No CMakeLists.txt in $SourceDir (point -SourceDir to the extracted source)."
}
if (-not (Get-Command cmake -ErrorAction SilentlyContinue)) {
    throw "cmake is not in PATH."
}
if (-not (Get-Command ninja -ErrorAction SilentlyContinue)) {
    throw "ninja is not in PATH (install it or use a CMake generator you have)."
}

$env:PSPDEV = $PspDev
$env:PATH = "$PspDev\bin;$env:PATH"

cmake -S $SourceDir -B "$SourceDir\$BuildDir" -G Ninja `
    -DPLATFORM=psp -DCMAKE_BUILD_TYPE=Release -DENABLE_WAD14=OFF -DENABLE_WAD17=OFF
if ($LASTEXITCODE -ne 0) { throw "cmake configure failed" }

cmake --build "$SourceDir\$BuildDir"
if ($LASTEXITCODE -ne 0) { throw "build failed" }

Write-Host ""
Write-Host "Built: $SourceDir\$BuildDir\EBOOT.PBP"
Write-Host "The runner itself is $SourceDir\$BuildDir\butterscotch.prx (usable as DATA.PSP)."

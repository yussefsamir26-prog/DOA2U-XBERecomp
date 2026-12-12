# Type checks the host code (the SDK runtime and the game's src) on a Windows runner.
#
# It is not a build: no recompiled game code exists here, so nothing links and no exe is produced.
# The game's code can only be generated from the player's own XBE, which cannot live in this repo.
# What this proves is that the sources compile: the SDK, the game's hooks and the merge between them.

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

# the MSVC environment: clang needs the Windows SDK and the C++ headers
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (-not (Test-Path $vswhere)) { throw "vswhere.exe was not found: no Visual Studio on this runner" }
$vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw "Visual Studio with the C++ workload was not found" }
$vcvars = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
if (-not (Test-Path $vcvars)) { throw "$vcvars was not found" }
cmd /c "`"$vcvars`" >nul && set" | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path "env:$($matches[1])" -Value $matches[2] }
}

# clang++ as build.bat finds it: the LLVM install, else the one beside Visual Studio
$clang = $null
foreach ($candidate in @(
        'C:\Program Files\LLVM\bin\clang++.exe',
        (Join-Path $vs 'VC\Tools\Llvm\x64\bin\clang++.exe'))) {
    if (Test-Path $candidate) { $clang = $candidate; break }
}
if (-not $clang) {
    $found = Get-Command clang++ -ErrorAction SilentlyContinue
    if ($found) { $clang = $found.Source }
}
if (-not $clang) { throw "clang++ was not found" }
Write-Host "clang++: $clang"
& $clang --version | Select-Object -First 1

$generated = Join-Path $root 'build-check/generated'
& python (Join-Path $root '.github/ci/make-generated-headers.py') --out $generated
if ($LASTEXITCODE -ne 0) { throw "make-generated-headers.py failed" }

$flags = @(
    '-std=c++20', '-fsyntax-only', '-march=x86-64-v2', '-fno-strict-aliasing', '-fms-extensions',
    '-DUNICODE', '-D_UNICODE', '-D_CRT_SECURE_NO_WARNINGS', '-DIMGUI_IMPL_VULKAN_NO_PROTOTYPES',
    "-I$root/src", "-I$root/sdk/runtime", "-I$generated",
    "-I$root/deps/imgui", "-I$root/deps/tomlplusplus/include",
    "-I$root/deps/SDL/include", "-I$root/deps/Vulkan-Headers/include",
    '-Wno-everything'
)

$sources = @()
foreach ($dir in @('sdk/runtime', 'src')) {
    $sources += Get-ChildItem -Path (Join-Path $root $dir) -Filter *.cpp -Recurse |
        Where-Object { $_.FullName -notmatch '\\cpu\\freestanding\\' } |
        ForEach-Object { $_.FullName }
}
if (-not $sources) { throw "no sources found" }

$failed = @()
foreach ($source in $sources) {
    $relative = $source.Substring($root.Length + 1)
    Write-Host "checking $relative"
    & $clang @flags $source
    if ($LASTEXITCODE -ne 0) { $failed += $relative }
}

if ($failed.Count -gt 0) {
    Write-Host ""
    Write-Host "these sources did not compile:"
    $failed | ForEach-Object { Write-Host "  $_" }
    exit 1
}
Write-Host ""
Write-Host "all $($sources.Count) host sources type check"

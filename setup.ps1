# Bir bosishda o'rnatish (Windows):  powershell -ExecutionPolicy Bypass -File setup.ps1 [-Demo]
param([switch]$Demo)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Test-Py($exe, $extra) {
    try {
        & $exe @extra -c "import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] < (3,14) else 1)" 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

$py = $null
foreach ($cand in @(@("py", @("-3.11")), @("py", @("-3.12")), @("python", @()), @("python3", @()))) {
    if (Get-Command $cand[0] -ErrorAction SilentlyContinue) {
        if (Test-Py $cand[0] $cand[1]) { $py = $cand; break }
    }
}

$useUv = $false
if (-not $py) {
    Write-Host "[!] Python 3.11+ topilmadi, o'rnatishga harakat qilinadi..."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install --id Python.Python.3.11 -e --silent --accept-package-agreements --accept-source-agreements
        $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"
        if (Test-Path $p) { $py = @($p, @()) }
    }
    if (-not $py) {
        if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
            Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
            $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
        }
        if (Get-Command uv -ErrorAction SilentlyContinue) { uv python install 3.11; $useUv = $true }
        else { Write-Error "Python o'rnatilmadi. https://www.python.org/downloads/ dan 3.11 o'rnating."; exit 1 }
    }
}

if ($useUv) {
    uv venv --python 3.11 .venv
    uv pip install --python .venv\Scripts\python.exe -r requirements.txt
} else {
    & $py[0] @($py[1]) -m venv .venv
    & .venv\Scripts\python.exe -m pip install --upgrade pip
    & .venv\Scripts\python.exe -m pip install -r requirements.txt
}

New-Item -ItemType Directory -Force data\sample_t1, data\sample_t2, outputs | Out-Null
& .venv\Scripts\python.exe --version
Write-Host "[OK] Muhit tayyor. Ishga tushirish:  .venv\Scripts\python.exe main.py --demo"
if ($Demo) { & .venv\Scripts\python.exe main.py --demo }

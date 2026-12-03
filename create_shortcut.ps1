# Ish stolida "AgroSky AI" yorlig'ini yaratadi (logotip bilan)
$ws = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath("Desktop")
foreach ($v in @(@("AgroSky AI", ""), @("AgroSky AI (telefon)", "lan"))) {
    $lnk = $ws.CreateShortcut((Join-Path $desk ($v[0] + ".lnk")))
    $lnk.TargetPath = Join-Path $PSScriptRoot $(if ($v[1] -eq "lan") { "run_app_lan.bat" } else { "run_app.bat" })
    $lnk.WorkingDirectory = $PSScriptRoot
    $lnk.IconLocation = Join-Path $PSScriptRoot "assets\agrosky.ico"
    $lnk.Save()
}
Write-Host "Ish stolida yorliqlar yaratildi."

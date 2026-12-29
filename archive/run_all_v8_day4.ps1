$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONPATH = (Get-Location).Path
if (Test-Path venv\Scripts\Activate.ps1) { . venv\Scripts\Activate.ps1 }
function Step($title, $cmd) {
    Write-Host "`n== $title =="
    Invoke-Expression $cmd
    if ($LASTEXITCODE -ne 0) { Write-Warning "$title exited with code $LASTEXITCODE" }
}
Step "0. Test suite (Days 2-3 must still pass)" "python -m pytest tests -q"
Step "1. E5 imperceptibility"                    "python tools\e5_imperceptibility.py"
Step "2. E7 robustness"                          "python tools\e7_robustness.py"
Step "3. E9 steganalysis"                        "python tools\e9_steganalysis.py"
Step "4. E11 magic scan"                         "python tools\e11_magic_scan.py"
Step "5. Merge into workbook"                    "python tools\merge_day4.py"
Write-Host "`nALL DONE (Day 4). Outputs in results\v2\"
Get-ChildItem results\v2 | Select-Object Name, Length

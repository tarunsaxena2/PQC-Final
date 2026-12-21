$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONPATH = (Get-Location).Path
if (Test-Path venv\Scripts\Activate.ps1) { . venv\Scripts\Activate.ps1 }
function Step($title, $cmd) {
    Write-Host "`n== $title =="
    Invoke-Expression $cmd
    if ($LASTEXITCODE -ne 0) { Write-Warning "$title exited with code $LASTEXITCODE" }
}
Step "0. Test suite"                "python -m pytest tests -q"
Step "1. Build 6.12b, Table 4.2, chapters" "python tools\build_report_text.py"
Write-Host "`n== 2. Banner check =="
$draft = Get-Content docs\v8\report\6_12b_draft.md -Raw
if ($draft -match "DRAFT - DO NOT SUBMIT") { Write-Warning "Banner present: numbers are NOT final-layer numbers." } else { Write-Host "No banner: numbers come from the ported layer on real clips." }
Write-Host "`n== 3. requirements.txt check =="
foreach ($p in "reedsolo","numpy","scipy","openpyxl") {
    $hit = Select-String -Path requirements.txt -Pattern $p -SimpleMatch -Quiet
    "{0,-10} pinned in requirements.txt: {1}" -f $p, $hit
}
Write-Host "`nALL DONE (Day 5)"
Get-ChildItem docs\v8\report | Select-Object Name, Length

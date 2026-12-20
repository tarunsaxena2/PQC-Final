$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONPATH = (Get-Location).Path
if (Test-Path venv\Scripts\Activate.ps1) { . venv\Scripts\Activate.ps1 }

Write-Host "== 1. Full test suite =="
python -m pytest tests -q

Write-Host "== 2. T20 + T21 only =="
python -m pytest tests -q -k "T20 or T21"

Write-Host "== 3. Policy table =="
New-Item -ItemType Directory -Force docs\v8 | Out-Null
python tools\policy_table.py | Tee-Object docs\v8\policy_table.txt

Write-Host "== 4. Day 2 demo still works =="
python tools\demo_v8_6.py

Write-Host "ALL DONE (Day 3)"

# run_all.ps1 - applies the week1_week2 package and runs every check, then commits and pushes.
# NOT TESTED in PowerShell yet (written without a PowerShell to run it). Read it once before you run it.
#
# Run from VS Code's terminal (PowerShell), in the repo root, with the branch tarun/tool-benchmark checked out:
#     powershell -ExecutionPolicy Bypass -File docs\week1_week2\scripts\run_all.ps1
# or, if you have not unzipped yet, copy this file to the repo root first and run it from there.
# It stops at the first step that fails and does not commit or push after that.
# While the GUI steps run (a few minutes) do not touch the mouse or keyboard and do not cover the window.

$ErrorActionPreference = "Stop"

function Step($title, [scriptblock]$cmd) {
    Write-Host "`n=== $title ===" -ForegroundColor Cyan
    $global:LASTEXITCODE = 0
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "FAILED at: $title" }
}

try {
    Set-Location C:\Users\DELL\Desktop\Project\PQC-Final
    if (-not (Test-Path .\.venv\Scripts\Activate.ps1)) { throw ".venv not found in this folder" }
    . .\.venv\Scripts\Activate.ps1
    if (-not $env:VIRTUAL_ENV) { throw "venv is not active" }
    if ((git branch --show-current) -ne "tarun/tool-benchmark") { throw "wrong branch: switch to tarun/tool-benchmark" }
    if (-not (Test-Path "$env:USERPROFILE\Downloads\week1_week2.zip")) { throw "week1_week2.zip not found in Downloads" }

    Step "checkpoint commit (only if something changed)" {
        if (git status --porcelain --untracked-files=no) { git commit -am "checkpoint before week 1+2 package" }
    }
    Step "unzip package" {
        New-Item -ItemType Directory -Force docs | Out-Null
        tar -xf "$env:USERPROFILE\Downloads\week1_week2.zip" -C docs
    }
    Step "apply code and tests" {
        Copy-Item docs\week1_week2\code\*.py code\ -Force
        Copy-Item docs\week1_week2\tests\*.py tests\ -Force
    }
    Step "facade selftest" { python code\facade_mock.py }
    Step "benchmark selftest" { python code\pqc_stego_benchmark.py --selftest }
    Step "pytest" { python -m pytest tests -q }
    Step "e2e check (mock facade)" { python code\e2e_all_modes.py }
    Step "T12 GUI smoke test" { python docs\week1_week2\tools\smoke_t12_gui.py }
    Step "screenshots: benchmark GUI" { python docs\week1_week2\tools\capture_gui_shots.py benchmark }
    Step "screenshots: Keygen, Hide, Extract" { python docs\week1_week2\tools\capture_gui_shots.py tabs }
    Step "workbook inventory" {
        python docs\week1_week2\tools\inventory_workbook.py results\quick_run.xlsx results\workbook_inventory_actual.md
    }
    Step "machine spec" { python docs\week1_week2\tools\collect_machine_spec.py }
    Step ".gitignore" {
        foreach ($line in @("gui_run.xlsx", "keys/", "dk_*.bin", "tmp_test/")) {
            if (-not (Select-String -Path .gitignore -SimpleMatch -Pattern $line -Quiet)) { Add-Content .gitignore $line }
        }
    }
    Step "repo hygiene (BOM, conflict markers)" { python docs\week1_week2\tools\check_repo_hygiene.py }
    Step "commit" {
        git add code tests docs results .gitignore
        git status --short
        git commit -m "Week 1 and 2 and facade v2: GUI, harness, export, tests, integration tools, docs"
    }
    Step "push" { git push }

    Write-Host "`nDONE" -ForegroundColor Green
    git log --oneline -3
}
catch {
    Write-Host "`nSTOPPED: $_" -ForegroundColor Red
}

# Run from the repo root (PQC-Final), branch tarun/tool-benchmark, after: git pull
# Usage: powershell -ExecutionPolicy Bypass -File scripts\apply.ps1 -Zip "$env:USERPROFILE\Downloads\PQC_Tarun_Week3_remaining.zip"
param([string]$Zip)
$tmp = Join-Path $env:TEMP "pqc_w3"
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
Expand-Archive -Path $Zip -DestinationPath $tmp
$src = Join-Path $tmp "PQC_Tarun_Week3_remaining"
foreach ($d in "docs\week3","docs\week1_2_leftovers","report\sections","report\appendices","report\claims") {
  New-Item -ItemType Directory -Force $d | Out-Null
  Copy-Item "$src\$d\*" $d -Recurse -Force
}
git status --short

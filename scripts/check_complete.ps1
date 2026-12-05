$ErrorActionPreference = "Continue"
$fail = 0; $warn = 0
function Chk($ok, $label) { if ($ok) { Write-Host "[ OK ] $label" -ForegroundColor Green } else { Write-Host "[FAIL] $label" -ForegroundColor Red; $script:fail++ } }
function Wrn($ok, $label) { if ($ok) { Write-Host "[ OK ] $label" -ForegroundColor Green } else { Write-Host "[WARN] $label" -ForegroundColor Yellow; $script:warn++ } }

Write-Host "`n== Environment ==" -ForegroundColor Cyan
$pv = (py -3.14 --version 2>&1) -join ""
Chk ($pv -match "3\.14") "Python 3.14 available ($pv)"
$ff = (ffmpeg -version 2>&1 | Select-Object -First 1) -join ""
Chk ($ff -match "ffmpeg version") "ffmpeg on PATH"

Write-Host "`n== Code and tests ==" -ForegroundColor Cyan
foreach ($f in "code\audio_layer\audio_core.py","code\pqc_stego_benchmark.py","tests\test_audio_core.py","tests\test_t9_wav.py","tests\test_t10_too_large.py") { Chk (Test-Path $f) $f }
$t = (py -3.14 -m pytest tests -q 2>&1) -join "`n"
Chk ($t -match "passed" -and $t -notmatch "failed|error") ("pytest: " + (($t -split "`n") | Select-Object -Last 1))
$tag = (git tag --list "audio-layer-final")
Chk ([bool]$tag) "tag audio-layer-final exists"
if ($tag) { $d = (git diff audio-layer-final --stat -- code/audio_layer/audio_core.py); Chk (-not $d) "audio_core.py unchanged since the freeze" }

Write-Host "`n== Week 1 to 2 outputs ==" -ForegroundColor Cyan
foreach ($f in "results\week1\yatharth\selftest_log.txt","report\specs\audio_layer_interface.md","report\specs\notation_sheet.md","results\week1\yatharth\ber_psnr.csv","references\verification\refs_10_18.csv","report\qkd_note\part_B_distance_keyrate.md","audio\carriers\clip_info.csv","results\week2\yatharth\wav_dither.csv","results\week2\yatharth\capacity_table.csv","report\reviews\yatharth_review_of_uday_container.md","report\notes\week2_note_yatharth.md") { Wrn (Test-Path $f) $f }
$wavs = @(Get-ChildItem audio\carriers -Filter *.wav -ErrorAction SilentlyContinue).Count
Chk ($wavs -eq 6) "6 carrier WAVs found ($wavs)"

Write-Host "`n== Week 3 results ==" -ForegroundColor Cyan
foreach ($f in "e5_summary.csv","e5_raw.csv","e6_step_summary.csv","e6_justification.md","e7_summary.csv","e9_results.csv","eq_check_mse.csv","eq420_recompute.csv","RESULTS_INDEX.md") { Chk (Test-Path "results\week3\yatharth\$f") "results\week3\yatharth\$f" }

Write-Host "`n== Report sections and week 4 files ==" -ForegroundColor Cyan
foreach ($f in "2_1_background","2_5_audio_steganography","2_7_research_gap","4_5_to_4_7_audio_design","5_4_5_5_audio_implementation","6_6_imperceptibility","6_9_robustness","6_12b_detectability","algorithms_1_2") { Chk (Test-Path "report\sections\$f.md") "report\sections\$f.md" }
foreach ($f in "report\figures\fig_4_1_qim.png","report\figures\fig_3_2_sdlc.png","report\tables\table_4_2.md","report\claims\yatharth_claims_rows.csv","slides\week4\yatharth_slides.md","audio\stego_samples\demo_metrics.csv","report\checks\yatharth_viva_answers.md") { Chk (Test-Path $f) $f }

Write-Host "`n== Blanks left in my files ==" -ForegroundColor Cyan
$files = @(Get-ChildItem report\sections\*.md, report\tables\*.md, report\claims\*.csv, report\checks\*.md, slides\week4\*.md, results\week3\yatharth\*.md -ErrorAction SilentlyContinue)
$blank = $files | Select-String -Pattern "____" | Group-Object Filename
Chk (-not $blank) "no ____ placeholders left"
foreach ($b in $blank) { Write-Host ("       {0}: {1} blank line(s)" -f $b.Name, $b.Count) -ForegroundColor Yellow }
$draft = $files | Select-String -Pattern "DRAFT|TODO" | Group-Object Filename
Wrn (-not $draft) "no DRAFT/TODO markers left"
foreach ($b in $draft) { Write-Host ("       {0}: {1}" -f $b.Name, $b.Count) -ForegroundColor Yellow }

Write-Host "`n== Git ==" -ForegroundColor Cyan
$st = git status --porcelain
Wrn (-not $st) "working tree clean"
$nm = git branch --no-merged main 2>$null
Wrn (-not $nm) "no unmerged branches"
$nm | ForEach-Object { Write-Host "       unmerged: $_" -ForegroundColor Yellow }
$ahead = git log origin/main..HEAD --oneline 2>$null
Wrn (-not $ahead) "nothing unpushed on the current branch"

Write-Host ""
if ($fail -eq 0) { Write-Host "RESULT: no failures, $warn warning(s)." -ForegroundColor Green } else { Write-Host "RESULT: $fail failure(s), $warn warning(s). Fix the [FAIL] lines first." -ForegroundColor Red }

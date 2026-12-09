param([switch]$Full, [double]$Step = 6)
$fail = 0; $warn = 0
function Chk($ok, $label) { if ($ok) { Write-Host "[ OK ] $label" -ForegroundColor Green } else { Write-Host "[FAIL] $label" -ForegroundColor Red; $script:fail++ } }
function Wrn($ok, $label) { if ($ok) { Write-Host "[ OK ] $label" -ForegroundColor Green } else { Write-Host "[WARN] $label" -ForegroundColor Yellow; $script:warn++ } }
function Has($paths) { foreach ($p in $paths) { Chk (Test-Path $p) $p } }
function RunPy($label, [string[]]$a) {
  $o = & py -3.14 @a 2>&1
  $ok = ($LASTEXITCODE -eq 0)
  Chk $ok $label
  if (-not $ok) { ($o | Select-Object -Last 4) | ForEach-Object { Write-Host "       $_" -ForegroundColor DarkRed } }
}
function Col($file, $col) { if (Test-Path $file) { (Import-Csv $file | ForEach-Object { $_.$col }) } else { @() } }

if (-not (Test-Path "code")) { Write-Host "Run this from the repo root (the folder containing code\)." -ForegroundColor Red; exit 1 }

Write-Host "`n=== WEEK 1 DAY 1: environment ===" -ForegroundColor Cyan
$pv = (py -3.14 --version 2>&1) -join ""
Chk ($pv -match "3\.14") "Python 3.14 via py launcher ($pv)"
$m = & py -3.14 -c "import numpy, scipy, cryptography, openpyxl, matplotlib, psutil, pytest; print('imports ok')" 2>&1
Chk (($m -join "") -match "imports ok") "packages import on 3.14 (numpy scipy cryptography openpyxl matplotlib psutil pytest)"
Has @("code\pqc_stego_benchmark.py", ".gitignore")
Wrn (Test-Path "results\week1\yatharth\selftest_log.txt") "results\week1\yatharth\selftest_log.txt"
Wrn (Test-Path "results\week1\yatharth\wheel_check.txt") "results\week1\yatharth\wheel_check.txt"
RunPy "benchmark --selftest exits 0" @("code\pqc_stego_benchmark.py","--selftest")

Write-Host "`n=== WEEK 1 DAY 2 to 5: spec, stub, notation, references, QKD note, talk ===" -ForegroundColor Cyan
Has @("code\audio_layer\audio_stub.py","tests\test_audio_stub.py","report\specs\audio_layer_interface.md","report\specs\notation_sheet.md")
Wrn (Test-Path "report\figures\audio_dataflow.png") "report\figures\audio_dataflow.png (or .md)"
Has @("results\week1\yatharth\ber_psnr.csv","references\verification\refs_10_18.csv","references\verification\claim_check_10_18.csv","report\notes\step_size_notes.md","report\qkd_note\part_B_distance_keyrate.md","slides\week1\yatharth_audio_talk.md","report\notes\yatharth_week1_issues.md")
Wrn (Test-Path "references\references.bib") "references\references.bib"
if (Test-Path "references\references.bib") {
  $n = (Select-String -Path references\references.bib -Pattern "^@").Count
  Wrn ($n -eq 36) "references.bib has $n entries (plan expects 36)"
}

Write-Host "`n=== WEEK 2 DAY 1: clips and ffmpeg ===" -ForegroundColor Cyan
$ff = (ffmpeg -version 2>&1 | Select-Object -First 1) -join ""
Chk ($ff -match "ffmpeg version") "ffmpeg on PATH"
$mp3 = (ffmpeg -hide_banner -encoders 2>&1) -join "`n"
Chk ($mp3 -match "libmp3lame") "ffmpeg has libmp3lame (needed for E7)"
$w = @(Get-ChildItem audio\carriers -Filter *.wav -ErrorAction SilentlyContinue)
Chk ($w.Count -eq 6) "6 carrier WAVs ($($w.Count) found)"
Has @("audio\carriers\sources.csv","scripts\make_clip_info.py","results\week2\yatharth\ffmpeg_check.md")
RunPy "make_clip_info.py runs" @("scripts\make_clip_info.py")
Chk (-not (Col "audio\carriers\clip_info.csv" "format_ok" | Where-Object { $_ -ne "True" })) "all clips format_ok = True (44.1k mono int16)"
Wrn (-not (Col "audio\carriers\clip_info.csv" "clipped_samples" | Where-Object { [int]$_ -gt 0 })) "no clip has clipped samples"
$blank = Import-Csv audio\carriers\sources.csv -ErrorAction SilentlyContinue | Where-Object { -not $_.licence -or -not $_.url }
Wrn (-not $blank) "sources.csv: licence and url filled for every clip"

Write-Host "`n=== WEEK 2 DAY 2 to 4: audio core, T7 to T10, capacity ===" -ForegroundColor Cyan
Has @("code\audio_layer\audio_core.py","tests\test_audio_core.py","tests\test_t9_wav.py","tests\test_t10_too_large.py","scripts\week2_wav_dither.py","scripts\capacity_table.py","results\week2\yatharth\wav_dither.csv","results\week2\yatharth\dither_note.md")
RunPy "T7, T8 (test_audio_core.py)" @("-m","pytest","tests\test_audio_core.py","-q")
RunPy "T9 (test_t9_wav.py)" @("-m","pytest","tests\test_t9_wav.py","-q")
RunPy "T10 (test_t10_too_large.py)" @("-m","pytest","tests\test_t10_too_large.py","-q")
$cap = & py -3.14 -c "import sys; sys.path.insert(0,'code/audio_layer'); import audio_core as a, numpy as np; print(a.capacity(np.zeros(882000,dtype=np.int16)))" 2>&1
Wrn (($cap -join "").Trim() -eq "51660") "capacity of 20 s clip = $(($cap -join '').Trim()) B (code value 51660; plan said 51652, team decision pending)"
RunPy "capacity_table.py --fixed 11 runs" @("scripts\capacity_table.py","--fixed","11")
Wrn (-not (Col "results\week2\yatharth\wav_dither.csv" "BER" | Where-Object { $_ -ne "" -and [double]$_ -gt 0 })) "wav_dither.csv: BER = 0 on every row"

Write-Host "`n=== WEEK 2 DAY 5: container review ===" -ForegroundColor Cyan
Has @("report\reviews\yatharth_review_of_uday_container.md","report\notes\week2_note_yatharth.md","references\pdfs_status_10_18.csv")
if (Test-Path "scripts\review_container_edge_cases.py") {
  $o = & py -3.14 scripts\review_container_edge_cases.py 2>&1
  $txt = $o -join "`n"
  Wrn ($txt -notmatch "PROBLEM") "container probe: no PROBLEM lines (needs Uday's real code and the hdr() fix)"
}

Write-Host "`n=== WEEK 3 DAY 1 to 5: experiments (existing results) ===" -ForegroundColor Cyan
$r3 = "results\week3\yatharth"
Has @("$r3\versions.txt","$r3\e6_step_sweep.csv","$r3\e6_step_summary.csv","$r3\e6_step_sweep.png","$r3\e6_justification.md","$r3\e5_raw.csv","$r3\e5_summary.csv","$r3\e7_raw.csv","$r3\e7_summary.csv","$r3\e9_results.csv","$r3\eq_check_mse.csv","$r3\eq420_recompute.csv","$r3\RESULTS_INDEX.md")
Chk (-not (Col "$r3\e5_summary.csv" "BER_max" | Where-Object { [double]$_ -gt 0 })) "E5: BER_max = 0 for every clip"
Chk ((Col "$r3\e5_raw.csv" "BER").Count -eq 180) "E5: 180 raw rows (6 clips x 30 trials): $((Col "$r3\e5_raw.csv" "BER").Count)"
$none = Import-Csv "$r3\e7_summary.csv" -ErrorAction SilentlyContinue | Where-Object { $_.attack -eq "none" }
Chk ($none -and [double]$none.BER_max -eq 0) "E7: attack 'none' gives BER 0"
Wrn ((Col "$r3\e9_results.csv" "magic_read_cover_true_step" | Where-Object { $_ -eq "True" }).Count -eq 0) "E9: magic never read from a cover file"
RunPy "eq_check.py runs" @("scripts\eq_check.py","--step","$Step")
RunPy "eq420_recompute.py runs" @("scripts\eq420_recompute.py","--step","$Step")
Has @("report\sections\6_6_imperceptibility.md","report\sections\6_9_robustness.md","report\sections\6_12b_detectability.md","report\claims\yatharth_claims_rows.csv")

Write-Host "`n=== WEEK 3 DAY 4 and WEEK 4 DAY 1 to 5: chapters, figures, slides ===" -ForegroundColor Cyan
Has @("report\sections\2_1_background.md","report\sections\2_5_audio_steganography.md","report\sections\2_7_research_gap.md","report\sections\4_5_to_4_7_audio_design.md","report\sections\5_4_5_5_audio_implementation.md","report\sections\algorithms_1_2.md")
RunPy "extract_snippets.py runs" @("scripts\extract_snippets.py")
RunPy "final_numbers.py runs" @("scripts\final_numbers.py")
RunPy "fig_4_1_qim.py runs" @("scripts\fig_4_1_qim.py","--step","$Step")
RunPy "fig_3_2_sdlc.py runs" @("scripts\fig_3_2_sdlc.py")
RunPy "check_numbers.py runs" @("scripts\check_numbers.py")
RunPy "rehearsal_numbers.py runs" @("scripts\rehearsal_numbers.py")
Has @("report\figures\fig_4_1_qim.png","report\figures\fig_3_2_sdlc.png","report\tables\table_4_2.md","report\tables\final_numbers.md","report\checks\yatharth_4_5_to_4_7_check.md","report\checks\yatharth_viva_answers.md","report\feedback\yatharth_comment_log.csv","slides\week4\yatharth_slides.md","audio\stego_samples\demo_metrics.csv","report\figures\demo_waveforms.png")
Wrn (-not (Col "audio\stego_samples\demo_metrics.csv" "BER" | Where-Object { [double]$_ -gt 0 })) "demo_metrics.csv: BER = 0 on every row"
$open = Import-Csv report\feedback\yatharth_comment_log.csv -ErrorAction SilentlyContinue | Where-Object { $_.status -eq "open" }
Wrn (-not $open) "no open supervisor comments in the comment log"

Write-Host "`n=== Blanks, stale numbers, BOM, merge markers ===" -ForegroundColor Cyan
$mine = @(Get-ChildItem report\sections\*.md, report\tables\*.md, report\claims\*.csv, report\checks\*.md, slides\week4\*.md, $r3\*.md -ErrorAction SilentlyContinue)
$bl = $mine | Select-String -Pattern "____" | Group-Object Filename
Wrn (-not $bl) "no ____ placeholders left"
$bl | ForEach-Object { Write-Host ("       {0}: {1} line(s)" -f $_.Name, $_.Count) -ForegroundColor Yellow }
$dr = $mine | Select-String -Pattern "DRAFT|TODO" | Group-Object Filename
Wrn (-not $dr) "no DRAFT or TODO markers left"
$cap2 = $mine | Select-String -Pattern "51,?652" | Group-Object Filename
Wrn (-not $cap2) "old capacity figure 51,652 not left in my files"
$all = Get-ChildItem -Recurse -Include *.py,*.md,*.csv,*.ps1,.gitignore -File | Where-Object { $_.FullName -notmatch "\\\.git\\|\\venv\\|\\__pycache__\\" }
$boms = $all | Where-Object { $b = [IO.File]::ReadAllBytes($_.FullName) | Select-Object -First 3; $b.Count -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF }
Wrn (-not $boms) "no file starts with a BOM"
$boms | ForEach-Object { Write-Host "       BOM: $($_.FullName)" -ForegroundColor Yellow }
$mk = $all | Select-String -Pattern "^(<<<<<<< |=======$|>>>>>>> )"
Chk (-not $mk) "no merge-conflict markers"
$mk | ForEach-Object { Write-Host "       marker: $($_.Path):$($_.LineNumber)" -ForegroundColor Red }

Write-Host "`n=== Full test suite and freeze ===" -ForegroundColor Cyan
$t = (& py -3.14 -m pytest tests -q 2>&1) -join "`n"
Chk ($t -match "passed" -and $t -notmatch "\d+ failed|\d+ error") ("pytest: " + (($t -split "`n") | Select-Object -Last 1))
$tag = git tag --list "audio-layer-final"
Wrn ([bool]$tag) "tag audio-layer-final exists"
if ($tag) { $d = git diff audio-layer-final --stat -- code/audio_layer/audio_core.py; Wrn (-not $d) "audio_core.py unchanged since the freeze" }

Write-Host "`n=== Git ===" -ForegroundColor Cyan
Write-Host "branch: $(git branch --show-current)"
Wrn (-not (git status --porcelain)) "working tree clean"
Wrn (-not (git branch --no-merged main 2>$null)) "no unmerged branches"
Wrn (-not (git log origin/main..HEAD --oneline 2>$null)) "nothing unpushed on this branch"

if ($Full) {
  Write-Host "`n=== FULL: re-running experiments (backup first) ===" -ForegroundColor Cyan
  Copy-Item $r3 -Destination "results\week4\yatharth\full_check_backup" -Recurse -Force
  RunPy "E5 (30 trials)" @("scripts\e5_imperceptibility.py","--step","$Step","--trials","30")
  RunPy "E7" @("scripts\e7_robustness.py","--step","$Step")
  RunPy "E9" @("scripts\e9_steganalysis.py","--step","$Step")
  RunPy "E6 step sweep" @("scripts\e6_step_sweep.py","step")
  RunPy "demo set" @("scripts\make_demo_set.py","--step","$Step")
  Write-Host "Compare with the backup: git diff --stat -- results/week3/yatharth" -ForegroundColor Cyan
}

Write-Host ""
if ($fail -eq 0) { Write-Host "RESULT: 0 failures, $warn warning(s)." -ForegroundColor Green } else { Write-Host "RESULT: $fail failure(s), $warn warning(s). Fix the [FAIL] lines first." -ForegroundColor Red }

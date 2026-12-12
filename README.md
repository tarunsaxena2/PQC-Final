# PQC Stego: Tarun, remaining work up to Week 3

Drafts for everything of your list that was still open up to Week 3 Day 5. Numbers come from results\final_results.xlsx on branch dev-vaibhav (built 2026-12-10). Nothing here is final: read, check against the workbook, then use.

## Apply (PowerShell, repo root)
    git checkout tarun/tool-benchmark
    git pull
    powershell -ExecutionPolicy Bypass -File scripts\apply.ps1 -Zip "$env:USERPROFILE\Downloads\PQC_Tarun_Week3_remaining.zip"
    git add docs report
    git commit -m "Tarun Week 3 drafts"
    git push

## What is inside
| Plan item | File |
|---|---|
| W3 D1 style guide, table template | docs\week3\day1\figure_style_guide.md, table_template.md |
| W3 D1 Chapter 6 skeleton (v7 map) | docs\week3\day1\chapter6_skeleton.md |
| W3 D1 claims-register template | report\claims\claims_register_template.csv |
| W3 D1 timing-window schedule | docs\week3\day1\timing_window_schedule.md |
| W3 D2 E2 record (Vaibhav ran it) | docs\week3\day2\e2_run_record.md |
| W3 D3 honest comparison table | docs\week3\day3\honest_comparison_table.md |
| W3 D3 6.12d | docs\week3\day3\6_12d_deployment_limits.md |
| W3 D4 chapters 3.1, 3.2, 3.6, 3.7, 5.1, 5.7, 5.8 | report\sections\ |
| W3 D4 QKD note (merged draft, B and C missing) | report\sections\qkd_note_merged_DRAFT.md |
| W3 D4 appendices A, B | report\appendices\ |
| W3 D5 6.2 to 6.5, 6.11 | report\sections\6_2_to_6_5_benchmark_results.md, 6_11_discussion.md |
| W3 D5 claims rows (22, your sections) | report\claims\claims_register_tarun_rows.csv |
| W3 D5 freeze steps | docs\week3\day5\repo_freeze_checklist.md |
| Open problems found | docs\week3\day5\discrepancies.md (read first) |
| W2 ring review of key layer | docs\week1_2_leftovers\ring_review_key_layer.md |

## Not done (needs you or others)
- Nothing ran on Windows. The test run was a Linux sandbox, Python 3.12, no liboqs.
- Section titles of 3.1, 3.2, 3.6, 3.7, 5.1, 5.7, 5.8 are proposed; the old report was not available.
- QKD note parts B (Yatharth) and C (Uday) are missing; part D needs your own access date; no deployment-time figure exists.
- Ref [28] fix and the audio review as [37]: open the source yourself first.
- Claims register: cell references are sheet and column names, not cell addresses.
- Week 4 items (figures 3.1, 3.5, Ch. 7, slides, merge, DOCX / PDF, exe, video) are not included.

<<<<<<< HEAD
# PQC Stego project - Tarun (Tool and Benchmark Lead): complete package, Week 1 + Week 2 + facade interface v2

One package for everything made so far for plan v7. It replaces the earlier week1_remaining, week2_remaining, week1_week2 and facade_v2_update zips.
Week 3 and Week 4 are not in here (not started). Read docs\progress_tracker.md and docs\remaining_work_week1_week2.md first: status of your 20 tasks, team status, open decisions.

## What is inside
    code\    pqc_stego_benchmark.py  v2: four-tab GUI, --only / --backend / --isolate, psutil memory, rho, JSON scrub
             facade_mock.py          mock facade, interface v2 (passphrase, backend, level mapping, zeroise, banner)
             tool_cli.py             keygen / hide / extract (hidden passphrase prompt)
             gui_tabs.py             Keygen, Hide, Extract tabs (masked passphrase fields)
             e2e_all_modes.py        13 end-to-end checks, writes results\e2e_report.csv
             facade_real_template.py call order with Vaibhav's function names (not functional)
    tests\   test_tool_layer.py, test_merge_results.py   18 tests (T3, T13, harness flags, facade, CLI, GUI logic, merge, hygiene)
    tools\   add_issues.py  collect_machine_spec.py  inventory_workbook.py  capture_gui_shots.py  smoke_t12_gui.py
             merge_results.py (JSON files to one workbook)  check_repo_hygiene.py (BOM and conflict markers)
    scripts\ run_all.ps1             applies everything and runs all checks in one go (untested in PowerShell)
    docs\
      progress_tracker.md  facade_interface_v2.md  e1_e4_json_format.md  team_messages.md
      e2_command_for_vaibhav.md  capacity_decision.md
      pqc_stego_benchmark_v1_to_v2.diff
      week1\day1 .. day5   leftover checklist, workbook inventory, benchmark plan, timing machine, refs 28-36, QKD note D, talk, section map
      week1\day2_already_in_repo   copies of files already in your repo (do not copy over)
      week2\               Day 1 to Day 5 notes, PowerShell usage, integration plan, bug log, ring review, README install draft

Updated 2026-12-08: refs 28 to 36 verified, claim check, library list, references_PQC.bib and the two missing entries (35, 36), README liboqs build block, download tracker, remaining-work list.

## 1. Apply it (PowerShell in VS Code, repo root, branch tarun/tool-benchmark)
    git status
    git commit -am "checkpoint before package"
    New-Item -ItemType Directory -Force docs | Out-Null
    tar -xf "$env:USERPROFILE\Downloads\week1_week2.zip" -C docs
    Copy-Item docs\week1_week2\code\*.py code\ -Force
    Copy-Item docs\week1_week2\tests\*.py tests\ -Force
If Yatharth needs the official v1 script on main first, open the PR for v1 and wait for the merge before the two Copy-Item lines.

## 2. Check it (expected: PASS, 18 passed, 13 e2e checks and no FAIL, T12 PASS)
    python code\facade_mock.py
    python code\pqc_stego_benchmark.py --selftest
    python -m pytest tests -q
    python code\e2e_all_modes.py
    python docs\week1_week2\tools\smoke_t12_gui.py        # do not touch the mouse while it runs
    Get-Content results\t12_gui_smoke.txt

## 3. Or all in one go
    powershell -ExecutionPolicy Bypass -File docs\week1_week2\scripts\run_all.ps1
It also takes the screenshots, runs the inventory and machine-spec tools, updates .gitignore, commits and pushes. It stops at the first failed step. Read it once first.

## 4. Single tools
    python docs\week1_week2\tools\capture_gui_shots.py benchmark     # 01 to 03 png in results\gui_shots
    python docs\week1_week2\tools\capture_gui_shots.py tabs          # 04 to 06 png
    python docs\week1_week2\tools\inventory_workbook.py results\quick_run.xlsx results\workbook_inventory_actual.md
    python docs\week1_week2\tools\collect_machine_spec.py
    python docs\week1_week2\tools\add_issues.py                      # only after pulling main, IDs must continue after teammates' rows
    python docs\week1_week2\tools\check_repo_hygiene.py              # BOM and conflict markers (add --fix-bom to remove a BOM)
    python docs\week1_week2\tools\merge_results.py results\final_results.xlsx results\final_results.json results\e1_*.json results\e2_*.json results\e4_*.json

## 5. Order of work
| Week | Day | Do | Where |
|---|---|---|---|
| 1 | 1 | screenshots as files | docs\week1\day1 |
| 1 | 3 | inventory, benchmark plan, machine specs, issues | docs\week1\day3 |
| 1 | 4 | refs 28 to 36 (needs the .bib), claim check, QKD note part D, merge A to D | docs\week1\day4 |
| 1 | 5 | talk, metrics, issue-log columns, section map | docs\week1\day5 |
| 2 | 1 to 3 | GUI, harness, export, tests | docs\week2\day1 to day3 |
| 2 | 4 | integration day (needs the other three modules) | docs\week2\day4_integration_plan.md, docs\facade_interface_v2.md |
| 2 | 5 | ring review of the key layer, README install draft, refs download | docs\week2\day5_* |

## 6. Commit (one command per line, if you did not use run_all.ps1)
    git add code tests docs results
    git status
    git commit -m "Week 1 and 2 and facade v2"
    git push

## 7. NOT done (needs you or the team)
- Everything was tested in a Linux sandbox (a virtual display for the GUI). Nothing ran on your Windows laptop. run_all.ps1 was not run in PowerShell at all.
- peak_wset exists only on Windows, so the memory delta was never filled in my tests. Check it on your laptop.
- The real facade is not written. Vaibhav's code was not seen: his function names come from his message only.
- hybrid-x25519 header decision (+32 B or separate file) is Uday's and open. The mock implements neither.
- The facade arguments qkd_key_file and out need agreement of all four members.
- liboqs-python is not installed on your laptop: every result so far is from the OpenSSL back-end, none is a headline result.
- Refs 28 to 36: checked on their source pages (docs\week1\day4\refs_28_36_verification.csv). Still yours: open each source and write your own opened_on date, add the report sentences to claim_check_T13.md, library requests, and add references_PQC_add_35_36.bib to references_PQC.bib. QKD note part D is a draft and needs your own access date. Parts A, B, C come from teammates.
- Timing machine and the way you run E2 on Vaibhav's machine are not decided. B_QKD must be compared with Eq. 6.2 (report about 739 B, code about 946 B). Capacity: console 51,660 B, Excel Summary 51,652 B.
- E5 to E9, the merge script for per-experiment JSON files, and all of Week 3 and Week 4 are not started.
=======
# PQC-Final
>>>>>>> origin/main

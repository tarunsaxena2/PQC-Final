# Final run order (after code freeze). Run in the venv: `venv\Scripts\activate`

| # | Step | Command | Who | Done when |
|---|---|---|---|---|
| 0 | Sync | `git pull` then `git merge origin/dev-vaibhav` | Tarun | no conflict |
| 1 | Readiness table | `python scripts\readiness_v2.py` | Tarun | see what is OPEN |
| 2 | Tests | `python -m pytest tests -q` (NOT plain `pytest`) | all | 0 failed |
| 3 | Selftest | `python code\tool_cli_v2.py selftest` | Tarun | OK |
| 4 | Booked window (charger on, CPU idle, High performance) | `python tools\v2_timing_window.py` | Tarun | `results\v2\raw` has >= 3 runs, `e8_median.csv` exists |
| 5 | Workbook | `python tools\make_workbook_v2.py` | Tarun | `results\v2\final_results_v2.xlsx` |
| 6 | Claims | `python scripts\claims_v2.py` | Tarun | `report\claims\claims_register_v2.csv`; N-01..N-04 filled |
| 7 | exe | `tools\build_exe_v2.bat` | Tarun | `dist\*.exe` selftest OK |
| 8 | exe full round trip | sign-keygen, pin-add, hide, extract --verify --sender | Tarun | VALID |
| 9 | T15 clean install | `docs\week5\t15_instructions_for_vaibhav.md` | Vaibhav | log committed |
| 10 | Commit | `git add -A` then `git commit -m "Week 5 final results"` | Tarun | clean tree |
| 11 | Tag | `scripts\release_v2.bat` | Tarun | tag created |
| 12 | Push | `git push origin main v2-hardening-final` | Tarun | on GitHub |

Do not touch tag `audio-layer-final`.
Step 4 must be repeated if any code under `code\` changes afterwards.

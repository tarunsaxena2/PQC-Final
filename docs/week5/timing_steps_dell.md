# D3 timing run on the DELL laptop (step by step)

Headline timing numbers come only from liboqs on the booked machine. Do not copy numbers from any other run.

1. Close Chrome, Edge, OneDrive sync and everything else: `taskkill /f /im chrome.exe`, `taskkill /f /im msedge.exe`. Pause OneDrive.
2. Plug in the charger. Power plan High performance: `powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c`.
3. Check the CPU: `typeperf "\Processor(_Total)\% Processor Time" -sc 10`. Continue only when the values stay below 10 %.
4. `cd C:\Users\DELL\Desktop\Project\PQC-Final` then `venv\Scripts\activate` (if you use the venv).
5. Run: `python tools\v2_timing_window.py --machine dell-laptop --runs 3 --backend liboqs`. Do not touch the laptop while it runs.
6. Check: `dir results\v2\raw` shows at least 3 raw files and `results\v2\e8_median.csv` exists.
7. `python scripts\readiness_v2.py`: the two D3 lines must say DONE.
8. Then D4: `python tools\make_workbook_v2.py`, then `python scripts\claims_v2.py`.
9. Commit and push: `git add -A`, `git commit -m "D3 timing window and D4 workbook"`, `git push origin main`.

If the preflight still refuses (CPU above 15 %), do not use `--force` for the final numbers.

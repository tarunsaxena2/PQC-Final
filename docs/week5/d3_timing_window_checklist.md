# D3 - booked timing window: E2 and E8 (Tarun)
Book 45-60 minutes on one machine (write machine, date and time in the group chat).
1. Close all apps (browser, IDE, chat), plug in the charger, power plan High performance (`powercfg /setactive SCHEME_MIN`).
2. `venv\Scripts\activate`, `cd` to the project, `git switch v2-hardening`.
3. `python tools\v2_timing_window.py --machine tarun-laptop --runs 3` (full run, not quick; the script checks CPU idle, charger, power plan and refuses to start otherwise).
4. Do not touch the laptop until it prints `wrote results\v2\e2_...json ... (median of 3 runs)`.
5. Raw output of every repeat stays in `results\v2\raw`. Commit `results\v2` (raw + median).
6. If a run is disturbed (notification, update), delete `results\v2\raw` and repeat; do not pick runs by value.
7. Then D4: `python tools\make_workbook_v2.py` and `python scripts\claims_v2.py`.

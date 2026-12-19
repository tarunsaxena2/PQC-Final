@echo off
REM Removes the files of the dashboard pages that were taken out (Week 5 Container v2 page, robustness test).
if exist dashboard\v2_ui.py del dashboard\v2_ui.py
if exist dashboard\robustness.py del dashboard\robustness.py
echo Done. Now run: git add -A  and commit.

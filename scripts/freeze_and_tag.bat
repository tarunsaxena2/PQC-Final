@echo off
REM Week 3 Day 5 checks. Run from CMD in C:\Users\Lenovo\Tarun-Pqc with venv active.
REM Do NOT push a tag before the team agrees on the final branch and on the numbers in docs\week3\day5\settled_numbers.md
cd /d C:\Users\Lenovo\Tarun-Pqc
call venv\Scripts\activate.bat
git fetch origin
REM Vaibhav's workbook is on branch dev-vaibhav; this copies only that one file into your folder
git checkout origin/dev-vaibhav -- results/final_results.xlsx
python scripts\verify_claims.py results\final_results.xlsx report\claims\claims_register_tarun_rows_with_cells.csv || goto :claimsfail
python -m pytest tests -q || goto :testfail
git status -sb
echo All checks passed. Tag only after the team agrees:   git tag week3-freeze   then   git push origin week3-freeze
goto :eof
:claimsfail
echo A claim does not match the workbook. Fix the report text or the claim, do not change the workbook by hand.
goto :eof
:testfail
echo pytest failed. Do not freeze.

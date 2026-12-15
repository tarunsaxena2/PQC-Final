@echo off
REM D5: checks, then the tag. Run only after sir's approval, sign-off, T15 pass and the booked-window results are committed.
REM It does NOT push. Push yourself:  git push origin v2-hardening v2-hardening-final
call venv\Scripts\activate.bat
git rev-parse --abbrev-ref HEAD | findstr /x "v2-hardening" >nul || (echo Not on branch v2-hardening & exit /b 1)
git diff --quiet && git diff --cached --quiet || (echo Uncommitted changes - commit first & exit /b 1)
if not exist results\v2\final_results_v2.xlsx (echo Missing results\v2\final_results_v2.xlsx - run tools\make_workbook_v2.py & exit /b 1)
if not exist report\claims\claims_register_v2.csv (echo Missing claims_register_v2.csv - run scripts\claims_v2.py & exit /b 1)
python -m pytest -q || (echo Tests failed & exit /b 1)
python code\tool_cli_v2.py selftest || exit /b 1
git tag -a v2-hardening-final -m "Week 5 v8 security hardening: final" || exit /b 1
echo Tag v2-hardening-final created locally. Not pushed.

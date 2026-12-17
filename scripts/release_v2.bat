@echo off
REM D5: checks, then the tag. Run only after sir's approval, sign-off, T15 pass and the booked-window results are committed.
REM Work happens on branch main (team decision). It does NOT push. Push yourself:  git push origin main v2-hardening-final
call venv\Scripts\activate.bat
git rev-parse --abbrev-ref HEAD | findstr /x "main" >nul || (echo Not on branch main & exit /b 1)
git diff --quiet && git diff --cached --quiet || (echo Uncommitted changes - commit first & exit /b 1)
python scripts\readiness_v2.py --strict || (echo Readiness check failed - see the table above & exit /b 1)
python -m pytest tests -q || (echo Tests failed & exit /b 1)
python code\tool_cli_v2.py selftest || exit /b 1
git tag -a v2-hardening-final -m "Week 5 v8 security hardening: final" || exit /b 1
echo Tag v2-hardening-final created locally. Not pushed.
echo Next: git push origin main v2-hardening-final

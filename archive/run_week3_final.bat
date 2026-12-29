@echo off
REM Run from C:\Users\Lenovo\PQC-Final in cmd, venv active, AFTER the real E1, E2 and E4 runs:   run_week3_final.bat
call venv\Scripts\activate.bat
echo == 1. full test suite (writes the junit file for the test table) ==
python -m pytest tests -q --junitxml=results\vaibhav\pytest_junit.xml
echo == 2. workbook: results\final_results.xlsx and .json ==
python tools\merge_final_results.py || goto fail
echo == 3. tables and figures from the results ==
python tools\make_report_tables.py || goto fail
python tools\make_static_tables.py || goto fail
python tools\make_diagrams.py || goto fail
python tools\make_test_table.py --no-run || goto fail
python tools\make_claims_rows.py || goto fail
echo.
echo Week 3 outputs are ready. Commit and tag them (see the instructions).
goto end
:fail
echo STOPPED: a step failed. Read the message above.
:end

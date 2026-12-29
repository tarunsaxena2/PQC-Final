@echo off
REM Run from C:\Users\Lenovo\PQC-Final in cmd, after run_week3_final.bat:   run_week4_final.bat
call venv\Scripts\activate.bat
echo == 1. pin the exact package versions ==
python tools\freeze_requirements.py --write || goto fail
echo == 2. full test suite (junit for the test table) ==
python -m pytest tests -q --junitxml=results\vaibhav\pytest_junit.xml
echo == 3. all-modes end-to-end check, synthetic carrier then a real clip ==
python code\e2e_real_modes.py || goto fail
python code\e2e_real_modes.py --carrier audio\carriers\speech1.wav || goto fail
set FACADE=facade_real
python code\e2e_all_modes.py
set FACADE=
echo == 4. code snippets copied from the repo ==
python tools\extract_snippets.py || goto fail
echo == 5. refresh the tables that depend on the tests ==
python tools\make_test_table.py --no-run || goto fail
echo == 6. final package check ==
python tools\final_check.py
goto end
:fail
echo STOPPED: a step failed. Read the message above.
:end

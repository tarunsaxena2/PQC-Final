@echo off
REM Run from C:\Users\Lenovo\PQC-Final in cmd:  run_week2.bat
call venv\Scripts\activate.bat
echo == Back-ends ==
python code\key_layer_cli.py backends
echo == Self-test (all levels, files, passphrase) ==
python code\key_layer_cli.py selftest
echo == All tests ==
python -m pytest tests -q
echo == BB84 regression log ==
python tools\run_bb84_regression.py > nul
echo Saved notes\vaibhav\week2\bb84_regression_log.txt
echo Done.

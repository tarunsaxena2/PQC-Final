@echo off
REM Your own E2 run with liboqs on your laptop (Week 3 Day 2). Run from CMD. Plug in the charger, close other apps.
REM Keep the results as a second machine's data. They are NOT mixed into final_results.xlsx without the team's decision.
cd /d C:\Users\Lenovo\Tarun-Pqc
call venv\Scripts\activate.bat
python -c "import oqs; print('liboqs', oqs.oqs_version())" || goto :fail
powercfg /getactivescheme
REM High performance plan (some laptops do not have it; then keep Balanced and write that in the report)
powercfg /setactive SCHEME_MIN
if not exist results mkdir results
echo === dry run (nothing from it goes into the report) ===
python code\pqc_stego_benchmark.py --cli --quick --isolate --only E2 --out results\e2_dry.xlsx --json results\e2_dry.json || goto :fail
pause
echo === real run, 30 trials, 3 warm-ups, liboqs first ===
python code\pqc_stego_benchmark.py --cli --isolate --only E2 --backend auto --pipe-trials 30 --warmups 3 --out results\e2_tarun-laptop.xlsx --json results\e2_tarun-laptop.json || goto :fail
if exist tools\collect_machine_spec.py python tools\collect_machine_spec.py
if exist tools\check_noise.py python tools\check_noise.py results\e2_tarun-laptop.json
powercfg /setactive SCHEME_BALANCED
echo Done. Send results\e2_tarun-laptop.json, the xlsx and the machine_spec json to the team.
goto :eof
:fail
powercfg /setactive SCHEME_BALANCED
echo FAILED. Read the error above.

@echo off
REM Week 5 (v8) key layer. Run from C:\Users\Lenovo\PQC-Final in cmd, venv active, on branch v2-hardening.
REM   run_week5_vaibhav.bat tests    T1-T4 + T16 with liboqs, plus the new v8 tests (log saved)
REM   run_week5_vaibhav.bat demo     sender-authentication demo (writes notes\vaibhav\week5\auth_demo_log.md)
REM   run_week5_vaibhav.bat dry      3-trial dry run of the E1 v2 rerun (never counts as data)
REM   run_week5_vaibhav.bat e1       real E1 v2 rerun in the booked window (plugged in, High performance)
REM   run_week5_vaibhav.bat table    rebuild the v2 byte table only (after Uday's container v2 spec is frozen)
REM   run_week5_vaibhav.bat figure   redraw the 6.12a figure
call venv\Scripts\activate.bat
if "%1"=="tests" goto tests
if "%1"=="demo" goto demo
if "%1"=="dry" goto dry
if "%1"=="e1" goto e1
if "%1"=="table" goto table
if "%1"=="figure" goto figure
echo Use: run_week5_vaibhav.bat tests ^| demo ^| dry ^| e1 ^| table ^| figure
goto end
:tests
if not exist results\vaibhav\v2 mkdir results\vaibhav\v2
python -c "import oqs; print('liboqs', oqs.oqs_version())" > results\vaibhav\v2\t1_t4_t16_liboqs_rerun.txt 2>&1
python -m pytest tests\test_t1_key_agreement.py tests\test_t2_cross_backend.py tests\test_t3_implicit_rejection.py tests\test_t4_hkdf.py tests\test_t16_bb84.py -v -rs >> results\vaibhav\v2\t1_t4_t16_liboqs_rerun.txt 2>&1
python -m pytest tests\test_v8_keys_v2.py tests\test_v8_key_reuse.py tests\test_v8_sender_auth.py tests\test_v8_sizes.py tests\test_v8_handoff_api.py -v -rs > results\vaibhav\v2\v8_key_layer_tests.txt 2>&1
python -m pytest tests -q > results\vaibhav\v2\full_suite.txt 2>&1
powershell -Command "Get-Content results\vaibhav\v2\t1_t4_t16_liboqs_rerun.txt -Tail 8; Get-Content results\vaibhav\v2\v8_key_layer_tests.txt -Tail 5; Get-Content results\vaibhav\v2\full_suite.txt -Tail 4"
goto end
:demo
python tools\v8_auth_demo.py
goto end
:dry
python tools\e1_v2_rerun.py --dry-run --machine vaibhav-laptop
goto end
:e1
python tools\e1_v2_rerun.py --machine vaibhav-laptop
goto end
:table
python tools\e1_v2_rerun.py --table-only
goto end
:figure
python tools\make_v8_figure.py
:end

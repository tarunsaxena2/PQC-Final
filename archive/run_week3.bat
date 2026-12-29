@echo off
REM Run from C:\Users\Lenovo\PQC-Final in cmd, venv active:   run_week3.bat dry | spec | e1 | e4 | mldsa
call venv\Scripts\activate.bat
if "%1"=="dry" goto dry
if "%1"=="spec" goto spec
if "%1"=="e1" goto e1
if "%1"=="e4" goto e4
if "%1"=="e2" goto e2
if "%1"=="mldsa" goto mldsa
echo Use: run_week3.bat dry ^| spec ^| e1 ^| e2 ^| e4 ^| mldsa
goto end
:dry
python tools\machine_spec.py --machine vaibhav-laptop
python tools\e1_key_exchange.py --dry-run --machine vaibhav-laptop
python tools\e4_qber_sweep.py --dry-run --machine vaibhav-laptop
python tools\e2_pipeline.py --dry-run --machine vaibhav-laptop
python tools\mldsa_demo.py
python -m pytest tests -q
goto end
:spec
python tools\machine_spec.py --machine vaibhav-laptop
goto end
:e1
python tools\e1_key_exchange.py --machine vaibhav-laptop
goto end
:e2
python tools\e2_pipeline.py --machine vaibhav-laptop
goto end
:e4
python tools\e4_qber_sweep.py --machine vaibhav-laptop
goto end
:mldsa
python tools\mldsa_demo.py
:end

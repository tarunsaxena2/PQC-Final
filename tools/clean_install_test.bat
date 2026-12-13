@echo off
REM T15 clean-install test. Run from the "x64 Native Tools Command Prompt for VS 2022" (liboqs needs the compiler):
REM     tools\clean_install_test.bat [branch]          (default branch: main; push your work to it first)
REM It clones the repository into a new folder, creates a new venv, installs requirements.txt exactly as the README says,
REM and runs the tests and the demo. For the strictest test, run it from a NEW Windows user account or Windows Sandbox.
set BRANCH=%1
if "%BRANCH%"=="" set BRANCH=main
set TARGET=%TEMP%\pqc_clean_test
set LOG=%TEMP%\pqc_clean_install.log
echo T15 clean install, branch %BRANCH% > %LOG%
where cl >nul 2>&1 || echo WARNING: cl.exe not found. Open the x64 Native Tools Command Prompt, or liboqs cannot build.
if exist "%TARGET%" rmdir /s /q "%TARGET%"
git clone --branch %BRANCH% https://github.com/tarunsaxena2/PQC-Final "%TARGET%" >> %LOG% 2>&1 || goto fail
cd /d "%TARGET%"
py -3.14 -m venv venv >> %LOG% 2>&1 || goto fail
call venv\Scripts\activate.bat
python -m pip install --upgrade pip >> %LOG% 2>&1
pip install -r requirements.txt >> %LOG% 2>&1 || goto fail
python -c "import oqs; print('liboqs', oqs.oqs_version())" >> %LOG% 2>&1 || goto fail
python -m pytest tests -q >> %LOG% 2>&1 || goto fail
python code\e2e_real_modes.py >> %LOG% 2>&1 || goto fail
set FACADE=facade_real
python code\e2e_all_modes.py >> %LOG% 2>&1
set FACADE=
python code\demo.py --out "%TARGET%\demo_out" >> %LOG% 2>&1 || goto fail
echo.
echo CLEAN INSTALL TEST PASSED
echo CLEAN INSTALL TEST PASSED >> %LOG%
type %LOG% | findstr /i "passed failed liboqs DEMO"
goto end
:fail
echo.
echo CLEAN INSTALL TEST FAILED. Last lines of the log:
powershell -NoProfile -Command "Get-Content '%LOG%' -Tail 25"
:end
echo Full log: %LOG%
cd /d %~dp0\..

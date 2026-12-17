@echo off
REM D5 (optional): single-file .exe of tool_cli_v2. Run in the project folder, venv active:  tools\build_exe_v2.bat
REM v1 of this script built an exe with NO ML-KEM back-end: key_layer loads its back-ends with importlib (invisible to
REM PyInstaller) and oqs.dll was not bundled. Fixed here: explicit --hidden-import key_layer.*_backend, oqs.dll copied in, runtime hook.
call venv\Scripts\activate.bat
pip install pyinstaller || goto fail
set OQSDLL=
for /f "delims=" %%i in ('python -c "import oqs; print(oqs.native()._name)" ^| findstr /i "\.dll"') do set OQSDLL=%%i
if "%OQSDLL%"=="" (echo Could not locate oqs.dll from the Python liboqs wrapper & goto fail)
echo Bundling %OQSDLL%
pyinstaller --noconfirm --clean --onefile --name pqc_stego_v2 --paths code ^
  --hidden-import key_layer.liboqs_backend --hidden-import key_layer.openssl_backend --hidden-import key_layer.pure_backend ^
  --hidden-import key_layer.stub --hidden-import key_layer.hybrid_x25519 --hidden-import key_layer.signing --hidden-import key_layer.bb84_sim ^
  --collect-all oqs ^
  --add-binary "%OQSDLL%;." --runtime-hook tools\pyi_rth_oqs.py ^
  --hidden-import container_header --hidden-import container_crypto --hidden-import container_v2 ^
  --hidden-import facade_real --hidden-import facade_v2 --hidden-import facade_cv2 --hidden-import facade_v2_mock ^
  --hidden-import sign_keys_v2 --hidden-import selftest_v2 ^
  --exclude-module matplotlib --exclude-module pandas --exclude-module tkinter --exclude-module pytest ^
  --exclude-module PIL --exclude-module pyarrow --exclude-module openpyxl ^
  code\tool_cli_v2.py || goto fail
dist\pqc_stego_v2.exe backends | findstr /i "available" | findstr /i /v "NOT" >nul || (echo exe built but NO back-end works & goto fail)
dist\pqc_stego_v2.exe backends
echo.
echo Test: dist\pqc_stego_v2.exe keygen --out keys_exe   then sign-keygen, hide --sign, extract --verify (use --container v2)
goto end
:fail
echo BUILD FAILED: the exe is optional; record the reason in docs\week5\limitations_v2.md
exit /b 1
:end

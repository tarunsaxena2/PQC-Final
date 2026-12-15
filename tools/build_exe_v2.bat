@echo off
REM D5 (optional, untested on Windows): single-file .exe of tool_cli_v2. Run in the project folder, venv active:  tools\build_exe_v2.bat
REM If PyInstaller has no wheel for Python 3.14 or liboqs.dll is not bundled, say so in the limitations note.
call venv\Scripts\activate.bat
pip install pyinstaller || goto fail
pyinstaller --noconfirm --onefile --name pqc_stego_v2 --paths code --collect-all oqs --hidden-import container_header --hidden-import container_crypto --hidden-import audio_layer.audio_core --hidden-import facade_real --hidden-import facade_v2 --hidden-import facade_v2_mock --hidden-import sign_keys_v2 code\tool_cli_v2.py || goto fail
dist\pqc_stego_v2.exe backends || goto fail
echo.
echo Test on a clean account: dist\pqc_stego_v2.exe keygen --out keys_exe   then sign-keygen, hide --sign, extract --verify
goto end
:fail
echo BUILD FAILED: the exe is optional; record the reason in docs\week5\limitations_v2.md
exit /b 1
:end

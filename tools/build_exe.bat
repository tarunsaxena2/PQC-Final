@echo off
REM OPTIONAL and UNTESTED here: build a single-file Windows .exe of the command-line tool with PyInstaller.
REM Run in the project folder with the venv active:   tools\build_exe.bat
REM If PyInstaller has no wheel for Python 3.14 or liboqs.dll is not bundled, skip this: the README install is the main route.
call venv\Scripts\activate.bat
pip install pyinstaller || goto fail
pyinstaller --noconfirm --onefile --name pqc_stego --paths code --collect-all oqs --hidden-import container_header --hidden-import container_crypto --hidden-import audio_layer.audio_core --hidden-import facade_real code\tool_cli_real.py || goto fail
dist\pqc_stego.exe backends
echo.
echo Test it on a clean account: dist\pqc_stego.exe keygen --out keys_exe
goto end
:fail
echo BUILD FAILED: this step is optional.
:end

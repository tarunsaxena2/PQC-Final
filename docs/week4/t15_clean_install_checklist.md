# T15 clean-install test (run by Vaibhav on a fresh Windows user account or Windows Sandbox; README author is Tarun)

Follow docs\week4\README_FINAL_WINDOWS_POWERSHELL.md exactly. Do not use anything already installed on your own account.
| Step | Result | Note |
|---|---|---|
| Install Python 3.14.x from python.org | | |
| git clone, py -3.14 -m venv venv, Activate.ps1 | | |
| pip install -r requirements.txt (liboqs-python builds on first import) | | |
| python -c "import oqs; print(oqs.oqs_version())" | | |
| python -m pytest tests -q (all pass) | | |
| selftest, keygen, hide, extract, wrong-key failure | | |
| python code\gui_real.py opens, four tabs | | |
| PyInstaller exe (optional): scripts\build_exe.bat, then dist\pqc_stego.exe keygen --out keys_exe | | |
Every README gap goes to Tarun the same day; the README is frozen on Day 3 evening.

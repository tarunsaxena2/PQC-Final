# Appendix A: exact commands (PowerShell)

The repository README (dev-vaibhav) uses Command Prompt (activate.bat). Plan v7 says PowerShell only, so use these and update the README.

```
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -c "import oqs; print(oqs.oqs_version())"
```
If scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. liboqs-python builds liboqs on first import, so run the last step from the "x64 Native Tools Command Prompt for VS 2022" the first time (needs Git, CMake, Visual Studio C++ Build Tools).

**Manual liboqs build (if pip fails).** Flags from plan v7, confirm with Vaibhav's actual build log: `-DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE`, add `-DOQS_USE_OPENSSL=OFF` if OpenSSL headers are missing, enable the ML-DSA algorithms, put oqs.dll on PATH or set OQS_INSTALL_PATH. Record the exact liboqs version and flags.

```
python -m pytest tests -q
python code\tool_cli_real.py selftest
python code\tool_cli_real.py keygen --level 768 --out keys
python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --mode pqc --out stego.wav
python code\tool_cli_real.py extract --stego stego.wav --dk keys\receiver_768.dk.enc --out recovered.txt
python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav
python code\tool_cli_real.py qkd-keyfile --out sim_qkd.key
python code\gui_real.py
```
Modes: `--mode pqc|hybrid-x25519|hybrid-qkdsim`; hybrid-x25519 needs `keygen --hybrid` (level 768); hybrid-qkdsim needs `--qkd-key-file sim_qkd.key` on hide and extract (a SIMULATION). Reproduce results: `python tools\machine_spec.py --machine my-laptop`, `python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge`, `python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json`, `python tools\make_report_tables.py`. Power plan: `tools\perf_mode.bat high` before, `normal` after. Dashboard (Stretch) and --dashboard are not in the repo yet.

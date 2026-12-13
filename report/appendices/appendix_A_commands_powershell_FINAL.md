# Appendix A: exact commands (PowerShell, Windows 10 / 11, Python 3.14)

## A.1 Install
```
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## A.2 liboqs-python
`requirements.txt` installs liboqs-python 0.16.0.2; it builds liboqs on the first import and needs Git, CMake and Visual Studio C++ Build Tools (open the "x64 Native Tools Command Prompt for VS 2022" for the first import).
```
python -c "import oqs; print(oqs.oqs_version())"
python -c "import oqs; print(oqs.get_enabled_kem_mechanisms())"
```
Manual build, only if pip fails (flags from plan v7; confirm with the key-layer owner's build log): `-DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE`, add `-DOQS_USE_OPENSSL=OFF` if OpenSSL headers are missing, enable the ML-DSA algorithms, put oqs.dll on PATH or set OQS_INSTALL_PATH. Record the exact liboqs version and flags.

## A.3 Tests and self-test
```
python -m pytest tests -q
python code\tool_cli_real.py selftest
python code\pqc_stego_benchmark.py --selftest
python code\pqc_stego_benchmark.py --cli --quick
```

## A.4 Tool, three modes
```
python code\tool_cli_real.py backends
python code\tool_cli_real.py keygen --level 768 --out keys
python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav --level 768
python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\<receiver>.ek --mode pqc --out stego.wav
python code\tool_cli_real.py extract --stego stego.wav --dk keys\<receiver>.dk --out recovered.txt
```
(use the file names that keygen printed). Other modes:
```
python code\tool_cli_real.py keygen --hybrid --out keys_hybrid                     # hybrid-x25519 key pair (level 768)
python code\tool_cli_real.py hide --mode hybrid-x25519 ...
python code\tool_cli_real.py qkd-keyfile --out sim_qkd.key                          # a SIMULATION shared out of band
python code\tool_cli_real.py hide --mode hybrid-qkdsim --qkd-key-file sim_qkd.key ...
python code\tool_cli_real.py extract --qkd-key-file sim_qkd.key ...
```
Options: `--gcm` (AES-GCM instead of CBC + HMAC), `--backend auto|liboqs|openssl|pure`. A wrong key, a wrong passphrase, a flipped bit or a missing QKD key file ends with an error and no output file.

## A.5 GUI and dashboard
```
python code\gui_real.py
pip install -r requirements_dashboard.txt
python code\tool_cli_real.py dashboard            # or: python code\pqc_stego_benchmark.py --dashboard
streamlit run dashboard\app.py                    # http://localhost:8501
```
The dashboard needs streamlit and plotly wheels for your Python 3.14.x; if there are none, skip it.

## A.6 Reproduce the results
```
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python tools\make_report_tables.py
python scripts\verify_claims.py results\final_results.xlsx report\claims\claims_register_tarun_rows_with_cells.csv
```
Plug in the charger and use the High performance power plan for timing runs.

## A.7 Package
```
tools\build_exe.bat          # optional: PyInstaller .exe, test it on a clean Windows account
```

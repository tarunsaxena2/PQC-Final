# PQC (ML-KEM) hybrid audio steganography: Windows, PowerShell

Hide a file in a 16-bit WAV with a post-quantum key exchange (ML-KEM / FIPS 203), AES-128-CBC + HMAC-SHA256, a keyed permutation and QIM on DCT mid-band coefficients. Windows 10 / 11 and Python 3.14.x only. No WSL, no Docker. (Replace the repository README.md with this file after the team has run it once; the old README mixes Command Prompt and PowerShell.)

## 1. Install (PowerShell)
```
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. Package versions are pinned in requirements.txt (the versions that produced the results). Nothing is compiled except liboqs.

## 2. liboqs (mandatory for headline numbers)
requirements.txt installs liboqs-python 0.16.0.2, which builds liboqs on the first import. It needs Git, CMake and Visual Studio C++ Build Tools; run the first import from the "x64 Native Tools Command Prompt for VS 2022".
```
python -c "import oqs; print(oqs.oqs_version())"
```
Expected: 0.16.0. If pip fails, build liboqs by hand (Appendix A.2: `-DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE`, `-DOQS_USE_OPENSSL=OFF` if OpenSSL headers are missing, oqs.dll on PATH or OQS_INSTALL_PATH). Without liboqs the tool still runs on the pure-Python back-end and prints "NOT the liboqs result"; such numbers are never headline.

## 3. Check
```
python -m pytest tests -q
python code\tool_cli_real.py selftest
python code\pqc_stego_benchmark.py --selftest
python code\pqc_stego_benchmark.py --cli --quick
```

## 4. Use: keygen, hide, extract
```
python code\tool_cli_real.py backends
python code\tool_cli_real.py keygen --level 768 --out keys
python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav --level 768
python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\<name>.ek --mode pqc --out stego.wav
python code\tool_cli_real.py extract --stego stego.wav --dk keys\<name>.dk --out recovered.txt
```
Use the file names printed by keygen. The dk file is passphrase-encrypted (scrypt). Wrong key, wrong passphrase, a flipped bit or a missing QKD key file: an error and no output file.

### The three modes
| Mode | What it adds | Extra step |
|---|---|---|
| pqc (default) | ML-KEM only | none |
| hybrid-x25519 | X25519 + ML-KEM-768 | `keygen --hybrid`, level 768 |
| hybrid-qkdsim | ML-KEM + a simulated BB84 key read from a file | `qkd-keyfile --out sim_qkd.key`, then `--qkd-key-file sim_qkd.key` on hide and extract. A SIMULATION shared out of band, not quantum security |

Options: `--gcm` (AES-GCM instead of CBC + HMAC), `--backend auto|liboqs|openssl|pure`.

## 5. GUI and dashboard
```
python code\gui_real.py
pip install -r requirements_dashboard.txt
python code\tool_cli_real.py dashboard
```
The dashboard (http://localhost:8501) is read-only, shows no secrets and works offline; skip it if streamlit or plotly has no wheel for your Python 3.14.x.

## 6. Reproduce the results
```
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python scripts\verify_claims.py results\final_results.xlsx report\claims\claims_register_tarun_rows_with_cells.csv
```
Timing runs: charger plugged in, High performance power plan, other apps closed.

## 7. Known limits
One Windows machine; MP3, resampling and trimming destroy the hidden data; the header has a fixed plaintext magic; key exchange does not authenticate the receiver; pure-Python ML-KEM is not constant-time; key wiping is best effort; BB84 is a simulation. See docs\week4\limitations_note.md.

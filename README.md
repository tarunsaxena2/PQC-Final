# PQC (ML-KEM) hybrid audio steganography

Hide a file inside a 16-bit mono WAV file. A post-quantum key exchange (ML-KEM, FIPS 203) gives the keys; the file is
encrypted and authenticated (AES-128-CBC + HMAC-SHA256, or AES-GCM) and embedded with keyed QIM in DCT coefficients.
ML-KEM replaces QKD for the key exchange: no quantum hardware, no distance limit, software only.
It sends more bytes than the BB84 classical channel; that is stated in the results, not hidden.

## Requirements
Windows 10 / 11 (64-bit), Python 3.14, Git, CMake and the Visual Studio C++ Build Tools (liboqs-python builds liboqs on
first import). No WSL or Docker.

## Install (Command Prompt)
```
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\activate.bat     
python -m pip install --upgrade pip
pip install -r requirements.txt
python -c "import oqs; print(oqs.oqs_version())"
```
Run the last two steps from the "x64 Native Tools Command Prompt for VS 2022" the first time, so liboqs can build.
If `import oqs` fails, the tool still runs on the pure-Python back-end, and every result is then labelled
"NOT the liboqs result". Only liboqs results are headline results.

## Check the installation
```
python -m pytest tests -q
python code\tool_cli_real.py selftest
```

## Use (command line)
```
python code\tool_cli_real.py keygen --level 768 --out keys
python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --mode pqc --out stego.wav
python code\tool_cli_real.py extract --stego stego.wav --dk keys\receiver_768.dk.enc --out recovered.txt
python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav
```
The passphrase (at least 8 characters) is asked with a hidden prompt. Options: `--level 512|768|1024`,
`--mode pqc|hybrid-x25519|hybrid-qkdsim`, `--gcm`, `--backend auto|liboqs|openssl|pure-python`.
Hybrid X25519: create the keys with `keygen --hybrid` (level 768). Hybrid QKD simulation: create the shared file with
`qkd-keyfile --out sim_qkd.key` and pass `--qkd-key-file sim_qkd.key` to hide and to extract. That key file is a
SIMULATION of QKD, not quantum security.

## Use (window)
```
python code\gui_real.py
```
Tabs: Keygen, Hide, Extract, Benchmark.

## Demo
```
python code\demo.py
python code\demo.py --mode hybrid-qkdsim --gcm --pause
```

## Reproduce the results
Quiet machine: charger plugged in, High performance power plan (`tools\perf_mode.bat high`), other apps closed.
```
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python tools\make_report_tables.py
```
`--merge` writes `results\final_results.xlsx` and `results\final_results.json`. Every number in the report comes from them.
Restore the machine afterwards: `tools\perf_mode.bat normal`.

## Limits
- Key exchange alone does not authenticate the receiver: sign the public key (ML-DSA demo: `python tools\mldsa_demo.py`).
- QIM embedding breaks under heavy processing (MP3, resampling, trimming); see the robustness results.
- The header has a fixed, plaintext magic value, so a stego file can be recognised as such (detectability limit).
- The pure-Python ML-KEM is not constant-time and is for validation only.
- Wiping keys from memory is best effort in Python.
- Results come from the stated Windows machine only; no Linux or embedded testing.

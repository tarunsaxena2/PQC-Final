# Install and usage (DRAFT, PowerShell only, Windows 10/11 64-bit, Python 3.14)

DRAFT: the liboqs build block is written from the plan flags and must be confirmed with Vaibhav's tested steps and version. Do not use WSL or Docker. Freeze this file on Week 4 Day 3, then Vaibhav tests it on a clean account.

## 1. Install Python 3.14 and create the environment
Install Python 3.14.x from python.org (tick "Add python.exe to PATH"). In PowerShell, in the project folder:

    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python --version

If PowerShell blocks the script: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. Install the packages (wheels only)
    python -m pip install --upgrade pip
    pip install --only-binary=:all: numpy scipy cryptography matplotlib openpyxl psutil pytest

If a package has no Python 3.14 wheel, do not compile it: write it in the issue log.

## 3. Install liboqs-python (mandatory for the headline results)
First try:

    pip install liboqs-python
    python -c "import oqs; print(oqs.get_enabled_kem_mechanisms()[:3])"

liboqs-python builds liboqs on first import and needs Git, CMake and the Visual Studio Build Tools (MSVC C++ workload).

If that fails, build liboqs from source (Developer PowerShell for VS, venv active). Steps below follow the plan v7 flags. CONFIRM the liboqs version and any flag change with Vaibhav's tested build before freezing this file:

    git clone --depth 1 --branch <LIBOQS_VERSION_FROM_VAIBHAV> https://github.com/open-quantum-safe/liboqs.git
    cmake -S liboqs -B liboqs\build -DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE -DOQS_BUILD_ONLY_LIB=ON -DCMAKE_INSTALL_PREFIX="$env:USERPROFILE\_oqs"
    # add -DOQS_USE_OPENSSL=OFF if the OpenSSL headers are missing
    # ML-DSA is built by default in recent liboqs; check it in the list below
    cmake --build liboqs\build --config Release --parallel 4
    cmake --install liboqs\build --config Release
    $env:OQS_INSTALL_PATH = "$env:USERPROFILE\_oqs"
    $env:PATH += ";$env:USERPROFILE\_oqs\bin"      # folder with oqs.dll
    python -c "import oqs; print(oqs.get_enabled_kem_mechanisms()[:3]); print([s for s in oqs.get_enabled_sig_mechanisms() if 'ML-DSA' in s])"

To keep OQS_INSTALL_PATH and PATH after closing PowerShell, set them in Windows Environment Variables, then open a new PowerShell window.

A failure is fixed in the build, never by changing the Python version. Open a new PowerShell window after changing PATH.

## 4. Pure-Python fallback
Without liboqs the tool still runs on the pure-Python and cryptography back-ends and prints that the result is not the liboqs result. Such numbers are never the headline.

## 5. Check the installation
    python code\pqc_stego_benchmark.py --selftest
    python -m pytest tests -q

## 6. Use the tool
    python code\tool_cli.py keygen --level 768 --out-dir keys
    python code\tool_cli.py hide --carrier cover.wav --file secret.txt --ek keys\ek_768.bin --level 768 --mode pqc --out stego.wav
    python code\tool_cli.py extract --stego stego.wav --dk keys\dk_768.bin --out recovered.txt
    python code\pqc_stego_benchmark.py          # GUI: Benchmark, Keygen, Hide, Extract

Modes (--mode):
- pqc (default): ML-KEM only. The receiver's public key is shared in advance.
- hybrid-x25519: ML-KEM plus X25519. Both public keys are in the receiver's key file.
- hybrid-qkdsim: ML-KEM plus a key read from the simulated-QKD key file (simulation, not quantum hardware). The same file must be given to hide and extract, shared outside the audio file:

      python code\tool_cli.py hide ... --mode hybrid-qkdsim --qkd-key-file qkd_sim.key
      python code\tool_cli.py extract ... --qkd-key-file qkd_sim.key

Keep dk secret. It is stored passphrase-encrypted. (TODO: describe the passphrase prompt after Vaibhav's module is integrated.)

## 7. Benchmark
    python code\pqc_stego_benchmark.py --cli --quick
    python code\pqc_stego_benchmark.py --cli --isolate --out results\full.xlsx --json results\full.json

Timing runs for the report are done only in the booked window on the frozen timing machine.

## 8. Known limits
No authentication from the key exchange alone. QIM is fragile to heavy processing such as MP3. Pure-Python ML-KEM is not constant-time. Key zeroising is best effort in Python. The simulated-QKD file is a simulation. Results come from the stated Windows machines only.

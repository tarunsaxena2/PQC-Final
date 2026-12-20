<p align="center">
  <img src="docs/readme/banner.svg" width="100%" alt="PQC (ML-KEM) hybrid audio steganography">
</p>

<h1 align="center">PQC (ML-KEM) Hybrid Audio Steganography</h1>

<p align="center">
  <b>Hide a file inside a 16-bit mono WAV, protected by post-quantum keys.</b>
</p>

<p align="center">
  <a href="#-quick-start">🚀 Quick start</a> &nbsp;•&nbsp;
  <a href="#-how-it-works">🧭 How it works</a> &nbsp;•&nbsp;
  <a href="#-live-dashboard">📊 Dashboard</a> &nbsp;•&nbsp;
  <a href="#-command-line">⌨️ Command line</a> &nbsp;•&nbsp;
  <a href="#-reproduce-the-results">🔬 Reproduce</a> &nbsp;•&nbsp;
  <a href="#-limits">⚠️ Limits</a>
</p>

<p align="center"><img src="docs/readme/cards.svg" width="100%" alt="Post-quantum keys, authenticated encryption, hidden in sound, measured results"></p>

A post-quantum key exchange (**ML-KEM, FIPS 203**) gives the keys. The file is encrypted and authenticated
(**AES-128-CBC + HMAC-SHA256**, or **AES-GCM**) and embedded with keyed **QIM in DCT coefficients**.

ML-KEM replaces QKD for the key exchange: no quantum hardware, no distance limit, software only.
It sends more bytes than the BB84 classical channel; that is stated in the results, not hidden.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## 🧭 How it works

```mermaid
flowchart LR
    subgraph S["📤 Sender"]
        direction TB
        A["Receiver's public key"] --> B["ML-KEM encapsulate"]
        B --> C["HKDF-SHA256<br/>K_AES · K_perm · K_MAC"]
        C --> D["Encrypt + authenticate"]
        D --> E["Keyed QIM in DCT"]
    end
    E --> W(["🎵 Stego WAV"])
    subgraph R["📥 Receiver"]
        direction TB
        F["Secret key + passphrase"] --> G["ML-KEM decapsulate"]
        G --> H["Same three keys"]
        H --> I["Extract, verify, decrypt"]
    end
    W --> F
    classDef key fill:#dbeafe,stroke:#2563eb,color:#1e1b4b
    classDef enc fill:#fae8ff,stroke:#c026d3,color:#1e1b4b
    classDef aud fill:#ccfbf1,stroke:#0d9488,color:#1e1b4b
    classDef file fill:#ffedd5,stroke:#ea580c,color:#1e1b4b,stroke-width:2px
    class A,B,F,G key
    class C,D,H enc
    class E,I aud
    class W file
```

| Mode | Secret comes from | Note |
|:--|:--|:--|
| 🟦 `pqc` | ML-KEM | Default. Levels 512, 768, 1024 |
| 🟪 `hybrid-x25519` | ML-KEM **and** X25519 | Level 768 only |
| 🟧 `hybrid-qkdsim` | ML-KEM **and** a simulated QKD key | A **simulation**, not quantum security |

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## 🚀 Quick start

> [!IMPORTANT]
> Windows 10 / 11 (64-bit), **Python 3.14**, Git, CMake and the **Visual Studio C++ Build Tools**.
> `liboqs-python` builds liboqs on first import. No WSL or Docker.

**Command Prompt**
```bat
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -c "import oqs; print(oqs.oqs_version())"
```

<details>
<summary><b>Using PowerShell instead</b></summary>

Replace the activation line with:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\venv\Scripts\Activate.ps1
```
</details>

> [!TIP]
> Run the last two steps from the **"x64 Native Tools Command Prompt for VS 2022"** the first time, so liboqs can build.
> The build takes several minutes. Do not close the window.

> [!CAUTION]
> `pip install liboqs-python` only installs the Python wrapper. The **first `import oqs`** builds the liboqs C library, and for that
> Git, **CMake (on PATH)** and the **Visual Studio C++ Build Tools** must be installed; use the "x64 Native Tools Command Prompt for
> VS 2022" (or a prompt where `cmake --version` and `cl` work). Without them the import stops with an error (for example
> `FileNotFoundError` or `SystemExit`). The tool and pytest then report liboqs as **not available**, liboqs tests are skipped, and
> timings are not headline results. Check with: `python -c "import oqs; print(oqs.oqs_version())"`.

> [!WARNING]
> If `import oqs` fails, the tool may fall back to the pure-Python back-end, and every result is then labelled
> **"NOT the liboqs result"**. Only liboqs results are headline results.

**Check the installation**
```bat
python -m pytest tests -q
python code\tool_cli_real.py selftest
```

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## 📊 Live dashboard

Hide a message, decrypt it, and see every parameter measured on your own computer.

```bat
pip install -r requirements.txt -r requirements_dashboard.txt
streamlit run dashboard\stego_app.py
```
Open <http://localhost:8501>.

<p align="center"><img src="docs/readme/dashboard.png" width="85%" alt="Dashboard result cards and measured parameters"></p>
<p align="center"><sub>Screenshot of one run. Your values depend on the file and the computer.</sub></p>

| Page | What you can do |
|:--|:--|
| 🔵 **Hide** | Hide text or a small file, choose level / mode / cipher, see the sender's keys, sign the stego file (ML-DSA-65) |
| 🟣 **Decrypt and measure** | Upload stego WAV, `.dk.enc` and passphrase → message → parameters → **PDF report**; keys and security tests below |
| 🔵 **Compare 3 audios** | 1 original, 2 stego, 3 audio after extraction → 19 computed parameters for each pair, 4 charts, CSV and PDF |

**Measured:** PSNR · SNR · MSE · RMSE · SSIM · correlation · BER · QBER (BB84 simulation) · avalanche effect ·
time of each stage · imperceptibility.
**Security tests:** steganalysis and signature check.

> [!NOTE]
> Quality parameters are available for files hidden by the running dashboard, because they compare against the
> original audio. Secrets are shown only as fingerprints.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## ⌨️ Command line

```bat
python code\tool_cli_real.py keygen --level 768 --out keys
python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --mode pqc --out stego.wav
python code\tool_cli_real.py extract --stego stego.wav --dk keys\receiver_768.dk.enc --out recovered.txt
python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav
```

The passphrase (at least 8 characters) is asked with a hidden prompt.

| Option | Values |
|:--|:--|
| `--level` | `512` · `768` · `1024` |
| `--mode` | `pqc` · `hybrid-x25519` · `hybrid-qkdsim` |
| `--gcm` | use AES-GCM |
| `--backend` | `auto` · `liboqs` · `openssl` · `pure-python` |

<details>
<summary><b>🟪 Hybrid X25519</b></summary>

Create the keys with `keygen --hybrid` (level 768).
</details>

<details>
<summary><b>🟧 Hybrid QKD simulation</b></summary>

Create the shared file with `qkd-keyfile --out sim_qkd.key` and pass `--qkd-key-file sim_qkd.key` to `hide` and to
`extract`. That key file is a **simulation** of QKD, not quantum security.
</details>

<details>
<summary><b>🛡️ Week 5 (v2): signature, separate ciphertext, container v2</b></summary>

`tool_cli_v2.py` is a superset of `tool_cli_real.py`. Add `--container v2` for the new container (no magic value,
AES-256-GCM, signature inside the encrypted block). Without it you get container v1 and a signature side file.

```bat
set PQC_STEGO_PASSPHRASE=your-passphrase
set PQC_STEGO_SIGN_PASSPHRASE=your-signing-passphrase
python code\tool_cli_v2.py --container v2 keygen --out keys        (768: hybrid X25519 + ML-KEM, files receiver_768_hybrid.*; add --plain for the classical pair)
python code\tool_cli_v2.py --container v2 sign-keygen --out keys --name alice
python code\tool_cli_v2.py --container v2 hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --out stego.wav --ct-file ct.bin --sign keys\alice.sigsk.enc
python code\tool_cli_v2.py --container v2 pin-add --store pins.json --name alice --vk keys\alice.sigvk --fingerprint <fingerprint from sign-keygen>
python code\tool_cli_v2.py --container v2 extract --stego stego.wav --dk keys\receiver_768.dk.enc --ek keys\receiver_768.ek --ct-file ct.bin --verify --pin-store pins.json --sender alice --out recovered.txt
```

| New option | What it does |
|:--|:--|
| `--ct-file F` | the KEM ciphertext goes to a separate file, not into the audio (give the same file to `extract`) |
| `--sign NAME.sigsk.enc` | the sender signs the embedded bytes with ML-DSA-65 (key made by `sign-keygen`) |
| `pin-add` | the receiver pins the sender key; the fingerprint must match (get it over a trusted channel) |
| `--verify --pin-store F --sender NAME` | `extract` checks the signature with the **pinned** key before decrypting; no output file if it fails |
| `--ek RECEIVER.ek` | `extract`, container v2 only: the receiver public key is needed to find the key blob |

Exit codes: `0` ok · `1` cancelled · `2` other error · `3` bad signature · `4` wrong key, passphrase or authentication ·
`5` missing or bad side file · `6` bad stego file, carrier or unsupported audio · `7` payload too large.
Full spec: `docs/week5/facade_v2_spec.md`. Limits of v2: `docs/week5/limitations_v2.md`.

A Windows `.exe` of the same tool: `tools\build_exe_v2.bat` (needs the venv with liboqs; about 70 MB, command line only).
</details>

## 🪟 Window app and demo

```bat
python code\gui_real.py
```
Tabs: Keygen, Hide, Extract, Benchmark.

```bat
python code\demo.py
python code\demo.py --mode hybrid-qkdsim --gcm --pause
```

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## 🔬 Reproduce the results

Quiet machine: charger plugged in, High performance power plan (`tools\perf_mode.bat high`), other apps closed.

```bat
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python tools\make_report_tables.py
```

`--merge` writes `results\final_results.xlsx` and `results\final_results.json`. Every number in the report comes from
them. Restore the machine afterwards: `tools\perf_mode.bat normal`.

## 🗂️ Project layout

```text
PQC-Final/
├── code/          key_layer/ · audio_layer/ · container · command line · window app
├── dashboard/     live hide / decrypt dashboard and results dashboard
├── tests/         pytest suite
├── tools/         benchmarks, checks, build scripts
├── scripts/       experiments (imperceptibility, robustness, steganalysis)
├── results/       measured data behind the report
├── report/        report sources and exports
└── docs/          design notes and weekly records
```

## 👥 Team

| Member | Area |
|:--|:--|
| 🔑 **Vaibhav Gautam** | Key layer (ML-KEM, HKDF) |
| 🎵 **Yatharth Raghuvanshi** | Audio layer (DCT, QIM) |
| 📦 **Uday Pratap Singh** | Container and integrity |
| 🧰 **Tarun Saxena** | Tool and benchmark |

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## ⚠️ Limits

> [!CAUTION]
> This is a student research project. Read these before trusting it with real secrets.

- 🔐 Key exchange alone does not authenticate the receiver: sign the public key (ML-DSA demo: `python tools\mldsa_demo.py`).
- 🎚️ QIM embedding breaks under heavy processing (MP3, resampling, trimming); see the robustness results.
- 🔍 Container v1 has a fixed, plaintext magic value, so a stego file can be recognised as such. Container v2 (`--container v2`) has none, but its key blob still sits at fixed first positions until the audio layer places it by key.
- ✍️ v2 signatures cover the embedded bytes, not the waveform: small audio noise that QIM tolerates is not reported. The receiver must get the sender's `.vk` over a trusted channel (pinning).
- 🐢 The pure-Python ML-KEM is not constant-time and is for validation only.
- ⏱️ A liboqs build made with MSVC warns that constant-time behaviour is not guaranteed by the compiler.
- 🧹 Wiping keys from memory is best effort in Python.
- 💻 Results come from the stated Windows machine only; no Linux or embedded testing.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

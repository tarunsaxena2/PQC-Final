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

**Measured:** PSNR · SNR · MSE · RMSE · SSIM · correlation · BER · QBER (BB84 simulation) · avalanche effect ·
time of each stage · imperceptibility.
**Security tests:** steganalysis, signature check, robustness attacks (the MP3 and resample attacks need `ffmpeg`).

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
- 🔍 The header has a fixed, plaintext magic value, so a stego file can be recognised as such (detectability limit).
- 🐢 The pure-Python ML-KEM is not constant-time and is for validation only.
- ⏱️ A liboqs build made with MSVC warns that constant-time behaviour is not guaranteed by the compiler.
- 🧹 Wiping keys from memory is best effort in Python.
- 💻 Results come from the stated Windows machine only; no Linux or embedded testing.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

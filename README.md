<p align="center">
  <img src="docs/readme/banner.svg" width="100%" alt="PQC (ML-KEM) hybrid audio steganography">
</p>

<h1 align="center">PQC (ML-KEM) Hybrid Audio Steganography</h1>

<p align="center">
  <b>Hide a file inside a sound recording. The key exchange is post-quantum, the encryption is authenticated, and every claim has a measurement behind it.</b>
</p>

<p align="center">
  <img alt="ML-KEM FIPS 203" src="https://img.shields.io/badge/ML--KEM-FIPS%20203-5b3df5?style=for-the-badge">
  <img alt="ML-DSA-65 FIPS 204" src="https://img.shields.io/badge/ML--DSA--65-FIPS%20204-c026d3?style=for-the-badge">
  <img alt="AES-256-GCM" src="https://img.shields.io/badge/AES--256--GCM-authenticated-0d9488?style=for-the-badge">
  <img alt="liboqs 0.16.0" src="https://img.shields.io/badge/liboqs-0.16.0-2563eb?style=for-the-badge">
  <br>
  <img alt="Python 3.14" src="https://img.shields.io/badge/Python-3.14-3776ab?style=flat-square&logo=python&logoColor=white">
  <img alt="Windows 10/11" src="https://img.shields.io/badge/Windows-10%20%2F%2011-0078d4?style=flat-square&logo=windows&logoColor=white">
  <img alt="669 tests passing" src="https://img.shields.io/badge/tests-669%20passing-16a34a?style=flat-square">
  <img alt="Release v2-hardening-final" src="https://img.shields.io/badge/release-v2--hardening--final-f59e0b?style=flat-square&logo=git&logoColor=white">
  <img alt="Readiness 15 of 15" src="https://img.shields.io/badge/readiness-15%2F15-16a34a?style=flat-square">
  <img alt="Streamlit dashboard" src="https://img.shields.io/badge/dashboard-Streamlit-ff4b4b?style=flat-square&logo=streamlit&logoColor=white">
</p>

<p align="center">
  <a href="#idea">💡 Idea</a> &nbsp;•&nbsp;
  <a href="#results">📈 Results</a> &nbsp;•&nbsp;
  <a href="#how">🧭 How it works</a> &nbsp;•&nbsp;
  <a href="#security">🛡️ Security</a> &nbsp;•&nbsp;
  <a href="#dashboard">📊 Dashboard</a> &nbsp;•&nbsp;
  <a href="#start">🚀 Quick start</a> &nbsp;•&nbsp;
  <a href="#cli">⌨️ Command line</a> &nbsp;•&nbsp;
  <a href="#repro">🔬 Reproduce</a> &nbsp;•&nbsp;
  <a href="#limits">⚠️ Limits</a>
</p>

<p align="center"><img src="docs/readme/cards.svg" width="100%" alt="Post-quantum keys, authenticated encryption, hidden in sound, measured results"></p>

> [!NOTE]
> **Release `v2-hardening-final`** (Week 5, "v8 security hardening", 28 Dec 2026): readiness check **15 of 15**,
> **669 tests passed, 2 skipped** on Windows 10 / Python 3.14, clean-install log kept in `results/vaibhav/t15_v2_log.txt`,
> timing window on the booked machine (Intel Core i5-12450H) in `results/v2/`.

<a id="idea"></a>

## 💡 The idea in one minute

Audio steganography tools often take their session key from **Quantum Key Distribution (QKD)**. Real QKD needs a dedicated quantum
link, works over a limited distance and needs special hardware, so an ordinary file-hiding tool cannot use it. Quantum computers will
also break today's public-key methods (RSA, elliptic curves).

This project replaces the QKD key layer with **ML-KEM (FIPS 203, from CRYSTALS-Kyber)**, a NIST-standardised, lattice-based key
exchange that runs in plain software on a classical channel. The shared secret is expanded with HKDF, the file is encrypted and
authenticated, and the bytes are hidden in the DCT coefficients of a 16-bit mono WAV with keyed quantisation-index modulation (QIM).

| | QKD (BB84) | **This tool (ML-KEM)** |
|:--|:--|:--|
| Hardware | quantum fibre or free-space link | **none, software only** |
| Distance limit | yes | **no** |
| Quantum-safe key exchange | by physics | **by lattice problem (Module-LWE)** |
| Bytes on the classical channel | 648 (+ 2,048 qubits) | 2,272 (ML-KEM-768) |

> The extra bytes are stated openly in the results, not hidden. The gain is deployment, not speed.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<a id="results"></a>

## 📈 Results at a glance

Every number below comes from a file in this repository (`results/`) and from the project report. Headline timings use the **liboqs**
back-end only.

<table>
<tr>
<td align="center" width="25%"><h3>0.622 ms</h3>ML-KEM-768 full exchange<br><sub>keygen + encaps + decaps, liboqs, 100 trials</sub></td>
<td align="center" width="25%"><h3>1.15× faster</h3>than BB84 post-processing<br><sub>0.718 ms simulated, optics excluded</sub></td>
<td align="center" width="25%"><h3>BER 0</h3>in 180 of 180 trials<br><sub>6 real clips × 30 trials, ≈ 87 dB PSNR</sub></td>
<td align="center" width="25%"><h3>0.5 – 1.3 %</h3>of end-to-end time<br><sub>is the key exchange</sub></td>
</tr>
</table>

**Key exchange** (E1, 100 trials, High performance power plan)

| Scheme | Back-end | Total (ms) | Bytes on the wire |
|:--|:--|--:|--:|
| ML-KEM-512 | liboqs | 0.424 | 1,568 |
| **ML-KEM-768** | **liboqs** | **0.622** | **2,272** |
| ML-KEM-1024 | liboqs | 0.844 | 3,136 |
| X25519 + ML-KEM-768 (hybrid) | liboqs | 0.750 | 2,336 |
| BB84 simulation (2,048 qubits) | simulation | 0.718 | 648 |
| ML-KEM-768 | pure Python (validation only) | 8.770 | 2,272 |

**Container overhead** (20 s clip, ML-KEM-768)

| Container | Fixed overhead | Share of the clip's capacity |
|:--|--:|--:|
| Version 1 (CBC + HMAC, plaintext magic) | 1,131 B | 2.2 % |
| Version 2, unsigned (no magic, AES-256-GCM) | 1,162 B | 2.25 % |
| Version 2 with an ML-DSA-65 signature | 4,471 B | 8.66 % |

**Audio layer of the shipped tool** (E5, five real clips, 30 trials each, embed fraction 0.3): PSNR 89.6 to 89.9 dB,
SNR 59.6 to 74.3 dB, **BER 0, no failures**.

**Header placement** (E11, 20 real files): a blind scan of the fixed region found the version 2 header in **0 of 20** files, while the
old version 1 control was flagged in **20 of 20**.

**Container version 2, end to end** (E8 full, booked machine, liboqs, ML-KEM-768, 2 real clips, 3 modes, 48 rows, medians of 3 runs)

| Check | Result |
|:--|:--|
| Round trip returns the original file | ✅ **48 of 48** identical |
| Wrong key | ✅ clean failure in 48 of 48 |
| Damaged WAV | ✅ clean failure in 48 of 48 |
| Wrong sender (signed rows) | ✅ clean failure (bad signature) in 24 of 24 |
| Missing QKD key file (`hybrid-qkdsim`) | ✅ clean failure in 16 of 16 |
| Hide time (signing included) | 101 – 128 ms unsigned, 166 – 191 ms signed |
| Extract time (signature check included) | 185 – 341 ms |

> [!NOTE]
> Where each number comes from: the **pipeline** timing (E2) was measured on the version 1 container; the **container** itself
> (E8) is version 2, as pack and unpack only (`e8_median.csv`, signature field as a stand-in) and end to end with real ML-DSA
> signing (`e8_full_median.csv`). The workbook, `results/v2/final_results_v2.json` and the dashboard **Results** page say which run
> each number comes from. The DELL laptop run of 22 Dec is kept in `results/v2_dell_old/` and is **not** quoted.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<a id="how"></a>

## 🧭 How it works

<p align="center"><img src="docs/readme/flow.png" width="100%" alt="Sender: receiver public key, ML-KEM encapsulate, HKDF, AES-256-GCM, optional ML-DSA-65 signature, keyed QIM in DCT, stego WAV. Receiver: secret key, ML-KEM decapsulate, same keys, extract, verify sender, decrypt."></p>
<p align="center"><sub>Diagram source: <a href="docs/readme/flow.mmd">docs/readme/flow.mmd</a></sub></p>


### Four layers, four owners

| Layer | What it does | Code |
|:--|:--|:--|
| 🔑 **Key layer** | ML-KEM-512/768/1024, hybrid modes, HKDF, ML-DSA-65 sender signatures, passphrase-protected key files | `code/key_layer/` |
| 📦 **Container** | Authenticated container; version 2 has no magic value, AES-256-GCM, signature inside the encrypted block | `code/container_v2.py` |
| 🎵 **Audio layer** | DCT, keyed QIM, keyed-dither QIM (v4), secret stego key, 10 % embed limit, built-in Reed-Solomon error correction | `code/audio_layer/` |
| 🧰 **Tool** | Command line with exit codes, Windows app, Streamlit dashboard, benchmarks | `code/tool_cli_v2.py`, `dashboard/` |

### Modes

| Mode | Secret comes from | Note |
|:--|:--|:--|
| 🟦 `pqc` | ML-KEM | Levels 512, 768, 1024 |
| 🟪 `hybrid-x25519` | ML-KEM **and** X25519 | Level 768 only; default key pair in version 2 |
| 🟧 `hybrid-qkdsim` | ML-KEM **and** a simulated QKD key | A **simulation**, not quantum security |

### ML-KEM back-ends

| Back-end | Role | Headline result? |
|:--|:--|:--|
| **liboqs** | the real library, default | ✅ yes |
| OpenSSL | fast cross-check, 768 and 1024 only | ❌ labelled "NOT the liboqs result" |
| pure Python | verified reference, validation only | ❌ labelled "NOT the liboqs result" |

### 🛡️ Week 5 hardening (container, key and audio "version 2")

- **No magic value.** The key blob is masked and placed at keyed positions; nothing in the file says "stego" at a fixed offset.
- **Authenticated sender.** ML-DSA-65 signature inside the container; the receiver **pins** the sender's key fingerprint and extraction
  stops before decryption if the signature is wrong.
- **Optional error correction** (`--ecc`): Reed-Solomon RS(255,223), 14.3 % parity, repairs a damaged burst.
- **Separate ciphertext** (`--ct-file`): the real KEM ciphertext travels outside the audio.
- **Clear failure codes**: wrong key, bad signature, missing file and oversized payload each have their own exit code.

<a id="security"></a>

## 🛡️ Security assessment

We tried to break our own tool. The full write-up with tables is in
[`docs/week5/security_assessment.md`](docs/week5/security_assessment.md); the scripts are in `scripts/security_audit/`.

<p align="center"><img src="docs/readme/security.svg" width="100%" alt="Real liboqs, tamper-proof, detectable by steganalysis, passphrase is the weakest link"></p>

| Question | What we found |
|:--|:--|
| 🧬 **Is the real liboqs ML-KEM used, not a demo?** | **Yes.** liboqs 0.16.0 reports FIPS 203 sizes (ML-KEM-768: public key 1,184 B, ciphertext 1,088 B, secret 32 B). A real hide and extract makes exactly one liboqs keygen, encaps and decaps of the chosen level and one ML-DSA-65 keygen, sign and verify. A secret made by liboqs is decapsulated to the same value by the pure-Python and OpenSSL back-ends, and the other way round. `--mock` exists only as an explicit flag for flow tests. Same result on Linux and on the project's Windows laptop |
| 🛡️ **Can a file be tampered with?** | 120 trials (bit flips, bursts, truncation, damaged WAV header, damaged ciphertext file, with and without `--ecc`): **0 wrong plaintexts**. 84 refused, 36 returned the identical file. A wrong passphrase, wrong sender key or missing side file stops with its own exit code |
| 🤖 **Can machine learning break it?** | **Not the cryptography.** ML-KEM and AES-256-GCM have no known practical attack, classical or quantum (as far as we know). But **statistics and machine learning can detect that audio carries hidden data**: a random forest reached AUC 1.00 on our test clips even for a 150 B payload. The tool hides the *content*, not the *existence* |
| 🔑 **What is the weakest link?** | The **passphrase** that protects the key file. With scrypt (about 74 ms per guess on one core) 8 lowercase letters can fall in months on a large cluster; 12 random characters or 6 diceware words are out of reach |

> [!IMPORTANT]
> Say it as it is: **confidential and authenticated, but not stealthy.** Use a passphrase of 12 or more random characters and sign
> with `--sign` plus a pinned sender key. This is our own review, not an independent audit.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

### Audio layer v4: keyed dither

Each changed DCT coefficient gets a secret offset derived from the stego key, so values no longer sit on a public grid.
In a small test (30 ten-second clips from 6 recordings, random forest, tested on a recording not used in training),
detector AUC fell from 1.00 to about 0.68 (0.50 is guessing). Hidden data can **still be detected**. The test used the audio
layer alone. Stego files made before v4 cannot be opened. The result tables in this file were measured before v4.

<a id="dashboard"></a>

## 📊 Live dashboard

The **Hide → Full tool** view always signs, checks the pinned keys, uses a stego key and rejects replays. The **Key trace** view and
the **Decrypt and measure** page still use the old version 1 pipeline and are for learning only.

One Streamlit app shows everything: the machine, liboqs and every back-end, hiding and extracting, attacks, results and release status.

```bat
pip install -r requirements.txt -r requirements_dashboard.txt
streamlit run dashboard\stego_app.py
```
Open <http://localhost:8501>.

| Page | What you can do |
|:--|:--|
| 🏠 **Overview** | Every function of the project and what works on this computer |
| 🖥️ **System** | Python, liboqs and liboqs-python versions, every ML-KEM back-end, a live ML-KEM test, an ML-DSA-65 sign/verify test, packages and result files |
| 🔵 **Hide** | **Full tool:** choose the technique (liboqs, OpenSSL, pure Python), level, mode, signature, error correction, separate ciphertext; see capacity, quality numbers and **attack tests with exit codes**. **Key trace:** every key step shown, feeding the next page |
| 🟣 **Decrypt and measure** | Upload stego WAV, `.dk.enc` and passphrase → message → parameters → **PDF report** |
| 🟢 **Compare 3 audios** | Original, stego, extracted → 19 computed parameters per pair, 4 charts, CSV and PDF |
| 📈 **Results** | E1 key exchange, E2 pipeline, E8 container, tool-layer E5/E7/E9/E11, the reference layer (kept apart) and the claims register |
| ✅ **Status and docs** | Release readiness table (computed from the repository) and the Week 5 documents |

<p align="center"><img src="docs/readme/dashboard_hide.png" width="92%" alt="Hide page: capacity cards, hide and extract result, signature valid, quality numbers"></p>
<p align="center"><sub>Hide page after one run: ML-KEM-768 with an ML-DSA-65 signature, the extracted file equals the original and the signature is valid.</sub></p>

<table>
<tr>
<td width="50%"><img src="docs/readme/dashboard_system.png" alt="System page: Python, liboqs, back-ends"></td>
<td width="50%"><img src="docs/readme/dashboard_results.png" alt="Results page: key exchange table and chart"></td>
</tr>
<tr>
<td align="center"><sub><b>System</b>: versions and every back-end</sub></td>
<td align="center"><sub><b>Results</b>: stored numbers with their source</sub></td>
</tr>
</table>

<p align="center"><sub>Screenshots were taken on a Linux build machine; on your Windows computer the System page shows your own values.
Quality numbers need the original audio, so they exist for files hidden by the running dashboard. Secrets are shown only as fingerprints.</sub></p>

**Measured:** PSNR · SNR · MSE · RMSE · SSIM · correlation · BER · QBER (BB84 simulation) · avalanche effect · time of each stage ·
imperceptibility. **Security tests:** steganalysis, signature check, and the attack tests on the Hide page.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<a id="start"></a>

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
The last command must print `0.16.0`.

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
> Git, **CMake (on PATH)** and the **Visual Studio C++ Build Tools** must be installed. Without them the import stops with an error
> (for example `FileNotFoundError` or `SystemExit`). The tool and pytest then report liboqs as **not available**, liboqs tests are
> skipped, and timings are not headline results.

> [!WARNING]
> The default back-end is liboqs and there is no silent fallback: if `import oqs` fails, choose another back-end
> explicitly with `--backend`. Its results are labelled **"NOT the liboqs result"**.

**Check the installation**
```bat
python -m pytest tests -q
python code\tool_cli_v2.py selftest
python code\tool_cli_v2.py backends
```

**Try it in 60 seconds:** `streamlit run dashboard\stego_app.py` → **Hide** → type two passphrases → **Hide, extract and check** → **Run attack tests**.

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<a id="cli"></a>

## ⌨️ Command line

> [!NOTE]
> This section follows `main` (Week 6 security fixes, in progress). The results above belong to release `v2-hardening-final`.

Run from the project folder. Passphrases are asked with a hidden prompt (at least 12 characters). Carriers must be
mono, 16-bit, 44.1 kHz PCM WAV. Container version 2 is the default.

**Carrier length:** only 10% of a clip's capacity may be used, so use a clip of **60 s** (below about 40 s even a
tiny file does not fit). The 20 s clips in `audio\carriers` are too short.

**Stego key:** each sender-receiver pair has its **own** secret stego key file. Make it once, give it to the other
person over a trusted channel, and do not commit it. Without it the hidden data cannot be found.
```bat
python code\tool_cli_v2.py stego-keygen --out demo\pair.key
```

**1. Receiver, once:** make the key pair, an identity key, and sign the public key.
```bat
python code\tool_cli_v2.py keygen --out demo
python code\tool_cli_v2.py sign-keygen --out demo --name bob
python code\tool_cli_v2.py sign-ek --ek demo\receiver_768_hybrid.ek --sign demo\bob.sigsk.enc
```

**2. Sender, once:** make a signing key, and pin the receiver with the fingerprint that step 1 printed.
```bat
python code\tool_cli_v2.py sign-keygen --out demo --name alice
python code\tool_cli_v2.py pin-add --store demo\receiver_pins.json --name bob --vk demo\bob.sigvk --fingerprint BOB_FINGERPRINT
```

**3. Receiver, once:** pin the sender with the fingerprint that step 2 printed.
```bat
python code\tool_cli_v2.py pin-add --store demo\pins.json --name alice --vk demo\alice.sigvk --fingerprint ALICE_FINGERPRINT
```

**4. Sender hides, receiver extracts.**
```bat
echo Hello PQC> demo\secret.txt
python code\tool_cli_v2.py hide --carrier CARRIER_60S.wav --file demo\secret.txt --stego-key demo\pair.key --ek demo\receiver_768_hybrid.ek --sign demo\alice.sigsk.enc --receiver-pins demo\receiver_pins.json --receiver bob --out demo\stego.wav
python code\tool_cli_v2.py extract --stego-key demo\pair.key --stego demo\stego.wav --dk demo\receiver_768_hybrid.dk.enc --ek demo\receiver_768_hybrid.ek --pin-store demo\pins.json --sender alice --out demo\recovered.txt
```

On real use each person keeps only their own secret keys, and fingerprints are compared by phone or in person.
The `demo` folder holds private keys: do not commit it. An existing output file is kept unless you pass `--force`.

**With the Windows executable** (`tools\\build_exe_v2.bat` makes `dist\\pqc_stego_v2.exe`): use the same commands
and options, with `dist\\pqc_stego_v2.exe` in place of `python code\\tool_cli_v2.py`. For example:
```bat
dist\pqc_stego_v2.exe selftest
dist\pqc_stego_v2.exe stego-keygen --out demo\pair.key
dist\pqc_stego_v2.exe keygen --out demo
dist\pqc_stego_v2.exe hide --carrier CARRIER_60S.wav --file demo\secret.txt --stego-key demo\pair.key --ek demo\receiver_768_hybrid.ek --sign demo\alice.sigsk.enc --receiver-pins demo\receiver_pins.json --receiver bob --out demo\stego.wav
dist\pqc_stego_v2.exe extract --stego-key demo\pair.key --stego demo\stego.wav --dk demo\receiver_768_hybrid.dk.enc --ek demo\receiver_768_hybrid.ek --pin-store demo\pins.json --sender alice --out demo\recovered.txt
```

| Option | What it does |
|:--|:--|
| `--level` | `512` · `768` · `1024` |
| `--mode` | `pqc` · `hybrid-x25519` · `hybrid-qkdsim` |
| `--backend` | `auto` · `liboqs` · `openssl` · `pure-python` |
| `--container v1` | legacy container; the default is version 2 (AES-256-GCM, signature inside the encrypted block) |
| `--ct-file F` | the KEM ciphertext goes to a separate file; give the same file to `extract` |
| `--sign NAME.sigsk.enc` | sign with ML-DSA-65; required to `hide` |
| `pin-add` | the receiver pins the sender key; get the fingerprint over a trusted channel |
| `--pin-store F --sender NAME` | required to `extract`: the signature is checked with the **pinned** sender key |
| `--receiver-pins F --receiver NAME` | required to `hide`: the receiver public key must carry the pinned receiver signature |
| `--force` | replace an existing output file |
| `--stego-key F` | required in version 2: the pair's secret stego key (error correction is built in) |
| `--ek RECEIVER.ek` | `extract` with container v2: the public key is needed to find the key blob |

**Exit codes**

| Code | Meaning | Code | Meaning |
|:-:|:--|:-:|:--|
| `0` | ok | `4` | wrong key, passphrase or authentication |
| `1` | cancelled | `5` | missing or bad side file |
| `2` | usage or other error | `6` | bad stego file, carrier or audio |
| `3` | bad signature | `7` | payload too large |

<details>
<summary><b>🟧 Hybrid QKD simulation</b></summary>

Create the shared file with `qkd-keyfile --out sim_qkd.key` and pass `--qkd-key-file sim_qkd.key` to `hide` and to `extract`. That key
file is a **simulation** of QKD, not quantum security.
</details>

<details>
<summary><b>📦 One-file Windows program</b></summary>

`tools\build_exe_v2.bat` builds `dist\pqc_stego_v2.exe` (about 60 MB, command line only, liboqs bundled). It needs the venv with liboqs.
`python scripts\v2_flow_check.py --exe dist\pqc_stego_v2.exe` runs 14 checks of the full flow against it.
</details>

<details>
<summary><b>🪟 Window app and demo</b></summary>

```bat
python code\gui_real.py
python code\demo.py
python code\demo.py --mode hybrid-qkdsim --gcm --pause
```
The window app has four tabs: Keygen, Hide, Extract, Benchmark. The older `code\tool_cli_real.py` still works for container version 1.
</details>

Full specification: [`docs/week5/facade_v2_spec.md`](docs/week5/facade_v2_spec.md) · integration steps:
[`docs/week5/container_v2_integration.md`](docs/week5/container_v2_integration.md).

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<a id="repro"></a>

## 🔬 Reproduce the results

Quiet machine: charger plugged in, High performance power plan (`tools\perf_mode.bat high`), other apps closed (an antivirus scanning in
the background will spoil the timings).

```bat
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python tools\v2_timing_window.py
python tools\make_workbook_v2.py
python scripts\claims_v2.py
python scripts\readiness_v2.py
```

`results\v2\final_results_v2.xlsx` and `.json` hold the numbers; `report\claims\claims_register_v2.csv` links each claim in the report to
its workbook cell and says whether it rests on a run made after the Week 5 changes. Restore the machine afterwards:
`tools\perf_mode.bat normal`.

| Experiment | Question | Where |
|:--|:--|:--|
| E1 | How fast is each key exchange? | `results/vaibhav/`, `results/v2/` |
| E2 | How long does the whole pipeline take? | `results/v2/` |
| E4 | BB84 simulation against QBER | `results/v2/` |
| E5 | Is the stego file imperceptible? | `results/v2_tool/` |
| E6 | Which QIM step size? | report Table 6.8 |
| E7 | What survives noise, trimming, resampling, MP3? | `results/v2_tool/` |
| E8 | Container overhead and round trip | `results/v2/e8_median.csv` |
| E9 | Can statistics detect the embedding? | `results/v2_tool/` |
| E11 | Can the header be found at fixed positions? | `results/v2_tool/` |

## 🗂️ Project layout

```text
PQC-Final/
├── code/          key_layer/ · audio_layer/ · containers · command line · window app
├── dashboard/     Streamlit dashboard: System, Hide, Decrypt, Compare, Results, Status
├── tests/         pytest suite (669 tests)
├── tools/         benchmarks, timing window, workbook, build scripts
├── scripts/       readiness check, flow check, claims register, experiments, security_audit/
├── results/       measured data behind the report (v2 = Week 5 runs)
├── report/        report sources, claims register, exports
└── docs/          design notes, Week 5 specification, limits, sir's Q&A
```

<details>
<summary><b>📚 Where to read more</b></summary>

| Topic | File |
|:--|:--|
| Facade and exit codes | `docs/week5/facade_v2_spec.md` |
| How much fits in a clip | `docs/week5/capacity_v2.md` |
| Limits of version 2 | `docs/week5/limitations_v2.md` |
| Security assessment (real liboqs, attacks, ML steganalysis) | `docs/week5/security_assessment.md` |
| Open decisions (capacity, embed limit, audio layer) | `docs/week5/decisions_open.md` |
| Questions and answers for the viva | `docs/week5/sir_qa.md` |
| Status for the supervisor | `docs/week5/status_for_sir.md` |
| Audio layer status | `docs/week5/yatharth_audio_status.md` |
| Clean-install steps | `docs/week5/t15_instructions_for_vaibhav.md` |
</details>

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

## 👥 Team

B.Tech, Computer Science and Engineering, **Hindustan College of Science and Technology, Farah, Mathura** (Dr. A. P. J. Abdul Kalam
Technical University, Lucknow), session 2026-27. Project guide: **Diwakar Shrivastava**.

| Member | Roll number | Area |
|:--|:--|:--|
| 🔑 **Vaibhav Gautam** | 2300640100129 | Key layer (ML-KEM, HKDF, ML-DSA) |
| 🎵 **Yatharth Raghuvanshi** | 2300640100141 | Audio layer (DCT, QIM, error correction) |
| 📦 **Uday Pratap Singh** | 2300640100128 | Container and integrity |
| 🧰 **Tarun Saxena** | 2300640100127 | Tool, dashboard and benchmark |

<a id="limits"></a>

## ⚠️ Honest limits

> [!CAUTION]
> This is a student research project. Read these before trusting it with real secrets.

- 🔐 A key exchange alone does not authenticate anyone. Pin both ML-DSA fingerprints over a trusted channel; if you
  pin a wrong fingerprint, nothing protects you. The dashboard does not check the receiver key yet.
- ✍️ Signatures cover the embedded bytes, not the waveform: audio noise that QIM tolerates is not reported.
- 🎚️ QIM embedding **does not survive** noise of 1 LSB or more, MP3 compression, most trimming and resampling. Use lossless channels.
  Built-in error correction repairs small damage, not re-encoding.
- 🔍 **Statistical tests detect the embedding** (E9, at every payload ratio we tested). The tool hides the *header position* from a blind
  scan; it does not claim to be undetectable. Finding the hidden data also needs the secret stego key; the public key alone is not enough.
- 🧮 Capacity: the tool embeds at most 10 % of what a clip can hold. Signing costs about 3.3 KB of payload room.
- 🌀 `hybrid-qkdsim` is a **simulation** of BB84, not quantum security.
- 🐢 The pure-Python ML-KEM is not constant-time and is for validation only. A liboqs build made with MSVC warns that constant-time
  behaviour is not guaranteed by the compiler. Wiping keys from memory is best effort in Python.
- ⏱️ Timings are valid for their booked window on the stated Windows machine only (Intel Core i5-12450H, 27 Dec 2026). The E2
  pipeline timing uses container version 1. Container version 2 is timed by E8 (pack and unpack only, and end to end with signing).
  The sheets E5, E6, E7, key exchange and QBER sweep are from before the Week 5 changes and are marked **PRE-V2** in the workbook.
- 🧰 The clean-install test (T15) passed on a developer Windows account; the liboqs build was reused, not built from zero again.
- 🔑 The key file is only as strong as its passphrase (new keys need at least 12 characters, a floor rather than advice). A stego file is accepted once: it expires after 7 days and the receiver records it in `<secret key>.seen.db` (keep that file; deleting it allows a replay). Keep the key folder on a local disk: in a OneDrive or network folder the store can be locked, and extraction is then refused.
- 💻 Windows 10 / 11 and Python 3.14 only for the results. The security checks were also run on Linux.

Full list: [`docs/week5/limitations_v2.md`](docs/week5/limitations_v2.md).

<p align="center"><img src="docs/readme/divider.svg" width="100%" alt=""></p>

<p align="center"><sub>Built by four students, measured on one booked laptop, attacked by ourselves, honest about what it cannot do.</sub></p>

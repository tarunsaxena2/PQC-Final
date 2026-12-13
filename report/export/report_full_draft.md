# PQC (ML-KEM) Hybrid Audio Steganography: report (merged draft)

## Abstract

Quantum key distribution (QKD) needs dedicated quantum hardware, is limited in distance and is costly to deploy. This project studies ML-KEM (CRYSTALS-Kyber), a NIST-standardised post-quantum key-encapsulation mechanism, as a software alternative for the key exchange of a hybrid audio steganography tool. A message is hidden in a WAV file by a keyed permutation and quantisation index modulation (QIM) on DCT coefficients. The keys are derived with HKDF, and the payload is protected with AES-128-CBC and an HMAC-SHA256 tag (AES-GCM optional) in a container with a fixed header. Three modes are supported: pqc, hybrid-x25519 and hybrid-qkdsim. The tool was evaluated on Windows with Python 3.14, and the headline results use liboqs. Key exchange with ML-KEM-768 takes [E1_TIME] ms, and the full pipeline takes [E2_TIME] ms for a [E2_SIZE] KiB payload, so key exchange is a small share ([RHO] %) of the total latency. The container adds [OVERHEAD_B] bytes ([OVERHEAD_PCT] % of a 20 s clip's capacity). On six real clips the PSNR is [PSNR] dB and the BER is [BER]; [TAMPER_RESULT]. PQC sends more bytes than the BB84 classical channel ([B_PQC] B against [B_QKD] B), so its benefit is not fewer bytes but no quantum hardware, no distance limit and software deployment. The BB84 part is a simulation and does not provide quantum security. MP3 compression and heavy processing destroy the hidden data.

## 1 Introduction

**[MISSING: 1 Introduction, owner Vaibhav]**

## 2.1 Background

Heading in the report: ____ (check the report; the plan places Tarun's QKD paragraphs in 2.1 and 1.2)

Points to cover, each with a source you have opened:
1. Audio as a carrier: 16-bit PCM, 44.1 kHz mono; what a WAV file stores. [source ____]
2. DCT as a transform (Ahmed et al.): energy compaction, orthonormal form used here. [source ____, checked on source page]
3. Where the audio layer sits in the system: file -> AES + HMAC -> bits -> keyed permutation -> QIM on DCT -> dither -> 16-bit WAV.
4. Note: QKD distance and key-rate limits are in Tarun's merged QKD note. Link, do not repeat. Cite Part B only through the merged note.

## 2.2 to 2.4

**[MISSING: 2.2 to 2.4, owner Vaibhav]**

## 2.5 Audio steganography

Known plan issue: [28] is an image-steganography survey but is cited for audio claims here and in 6.10.4. Find an audio-steganography source or reword. Source found: ____ (opened, title/authors/year/DOI checked)

Subsections:
- Time-domain methods (LSB): idea, capacity, fragility. [source ____]
- Transform-domain methods (DCT, DWT, FFT): idea, robustness. [source ____]
- Quantization index modulation (Chen and Wornell): two quantizers, bit selects one, blind extraction. [source ____, page ____]
- Steganalysis of audio: what detectors look at. [source ____]
- Position of this work: QIM on mid-band DCT with a keyed permutation. State only what the cited sources say.

## 2.6 AES-CBC and integrity

**[MISSING: 2.6 AES-CBC and integrity, owner Uday]**

## 2.7 Research gap

Replace the old text. It must match Chapter 1 contributions (Vaibhav) and Chapter 7.

Draft (edit to the final facts; every claim below must be true of the final system):
Existing audio-steganography work typically evaluates ____ [sources]. Key exchange for such systems is usually ____ [sources]. QKD needs dedicated hardware and has distance limits (see the QKD note, Section 2.1). The gap addressed here:
1. Key exchange: ML-KEM (NIST FIPS 203), a software-deployable alternative to QKD, with a hybrid mode (X25519 + ML-KEM) and a simulated-QKD hybrid mode, benchmarked with liboqs. [numbers: ____ from final_results.xlsx]
2. Integrity layer: encrypt-then-MAC (AES-128-CBC + HMAC-SHA256, optional AES-GCM) over header, IV and ciphertext, with clean failure on tampering or wrong key. [numbers: ____ from E8]
3. Steganalysis: a statistical test of QIM stego (parity and lattice-offset chi-square) and a test of the fixed header's plaintext magic. [numbers: ____ from E9]
4. Evaluation on real clips: 6 clips (3 speech, 3 music), 30 trials, SNR, PSNR, BER, with robustness failures reported (E7). [numbers: ____ from E5, E7]

Limits to state: Windows and Python 3.14 only; pure-Python ML-KEM is not constant-time; QIM breaks under MP3, resampling and trimming; container v1 is detectable by design through its fixed header; key zeroising is best effort.

## 3.1 Workflow

> Section titles of 3.1, 3.2, 3.6, 3.7 are proposed from the section map. Confirm them against the college format and the old report.

The tool hides a file in a 16-bit mono WAV carrier in six steps. (1) The receiver creates an ML-KEM key pair; the public key (ek) is shared in advance and the private key (dk) is stored passphrase-encrypted (scrypt). (2) The sender encapsulates to ek and obtains a ciphertext and a shared secret. (3) HKDF expands the secret into 64 B: K_AES (16 B), K_perm (16 B) and K_MAC (32 B). (4) The file is encrypted with AES-128-CBC and authenticated with HMAC-SHA256 (encrypt-then-MAC); AES-GCM is an option. (5) The header is embedded at fixed positions and the body at positions chosen by a keyed permutation, using QIM with dither on mid-band DCT coefficients. (6) The receiver reads the header, decapsulates, derives the same keys, verifies the MAC, then decrypts.

Three modes select how the secret is made: pqc (default), hybrid-x25519 (X25519 and ML-KEM-768) and hybrid-qkdsim (ML-KEM and a simulated BB84 key read from a key file shared out of band; a simulation, not quantum security). A 1-byte mode field in the header tells the receiver which mode to use.

Figure 3.1 (workflow diagram) is redrawn in Week 4 Day 1 from tools/make_diagrams.py.

![Figure 3.1: Workflow of hide and extract](../figures/fig_3_1_workflow.png)

## 3.2 Development approach

The work was a 4-week sprint with four members, one layer each: key layer (Vaibhav), audio layer (Yatharth), container and integrity layer (Uday), tool and benchmark layer (Tarun). On Week 1 Day 2 each owner froze an interface and wrote a stub, so every layer could be built and tested alone: keygen / encaps / decaps / derive_keys, embed_header / extract_header / embed_body / extract_body / capacity, header_encode / header_decode / pack / unpack, and hide / extract. Week 2 Day 4 was the single integration day on which the facade replaced the stubs with the real modules. Rules: every change through the shared repository, a task is done only when tested, documented and reviewed by another member (ring review), and every number in the report comes from the final results workbook. Figure 3.2 (SDLC) is Yatharth's.

## 3.3 and 3.4 Data flow diagrams

**[MISSING: 3.3 and 3.4 Data flow diagrams, owner Uday]**

## 3.5 Architecture

**[MISSING: 3.5 Architecture, owner Vaibhav]**

![Figure 3.5: Architecture (layers, header with mode byte, MAC)](../figures/fig_3_5_architecture.png)

## 3.6 Software environment

| Item | Value |
|---|---|
| Operating system | Windows 10 / 11, 64-bit (results machine: Windows 11, build 10.0.26300) |
| Python | 3.14.x (results: 3.14.5) |
| ML-KEM back-ends | liboqs 0.16.0 via liboqs-python 0.16.0.2 (headline); pure-Python (validation only); OpenSSL through the cryptography wheel (not headline) |
| Libraries | cryptography 50.0.2, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, openpyxl 3.1.5, psutil 7.2.2, pytest 9.2.0 |
| Build tools for liboqs | Git, CMake, Visual Studio C++ Build Tools |
| Other | ffmpeg (for the MP3 and resampling experiment), PyInstaller (packaging) |

Versions are pinned in requirements.txt and recorded in every result sheet. Fix the mismatch: the old code docstring said cryptography >= 47 and the old report 50.0.2; final_numbers.md in the repo lists cryptography 51.0.0 and Python 3.14.10, which differs from the results sheet (50.0.2, 3.14.5). Use the results sheet and say which machine each list belongs to.

## 3.7 Evaluation design

Nine experiments. Sir's core: E1, E2, E4, E8 and the QKD note. Extras: E3, E5, E6, E7, E9.

| ID | Measures | Trials | Sheet |
|---|---|---|---|
| E1 | keygen, encaps, decaps time; key and ciphertext sizes; B_PQC and B_QKD; memory | 100 | KeyExchange |
| E2 | end-to-end pipeline, four schemes, 1 / 4 / 8 / 16 / 32 KiB: time per stage, rho = T_kx / T_total, wire bytes, memory, PSNR, BER | 30 | Pipeline, Pipeline_Raw_Trials |
| E4 | BB84 QBER sweep 0 to 13% | 30 per point | QBER_Sweep |
| E5 to E7 | imperceptibility, step-size sweep, robustness | see 6.6, 6.9 | E5, E6, E7 |
| E8 | hide / extract round trip, overhead, tamper | see 6.10 | E8_Container |
| E9 | steganalysis | see 6.12b | E9_Steganalysis |

Method: every experiment runs in a fresh python.exe started by the harness; 3 warm-ups first; time.perf_counter; population standard deviation. Memory is measured three ways: tracemalloc (Python heap only), psutil peak working set (process level) and an idle-process baseline; the report gives the delta and the raw peak. Correctness tests T1 to T16 must pass before any benchmark. No secret is written to the Excel or JSON files.

## 4.1 to 4.3 KEM, BB84, HKDF

**[MISSING: 4.1 to 4.3 KEM, BB84, HKDF, owner Vaibhav]**

## 4.4 AES-CBC and HMAC

4.4 Encryption and integrity of the container body

The payload is protected with AES-128 in CBC mode followed by an HMAC-SHA256 tag (encrypt-then-MAC).
For a payload P of n bytes, the sender pads P with PKCS#7 padding to P', draws a fresh 16-byte IV
and computes

    C_i = AES_K_AES( P'_i XOR C_(i-1) ),  C_0 = IV                       (4.x)
    T   = HMAC-SHA256( K_MAC, H || IV || C )                              (4.y)

where H is the container header (magic, version, security level, mode byte, KEM ciphertext, body
length). The body is IV || C || T and has 16 + 16(floor(n/16) + 1) + 32 bytes.

The receiver recomputes T and compares it with the received tag in constant time. Decryption is
performed only if the tags match. A wrong key, a modified header, IV, ciphertext or tag, and an
invalid length all give the same error message, and no partial output is produced.

Option: AES-128-GCM. (C, T) = AES-GCM( K_AES, N, P, AAD = H ) with a 12-byte nonce N and a 16-byte
tag. The body is N || C || T and has 12 + n + 16 bytes. CBC with HMAC is the default.

Keys: K_AES (16 B) and K_MAC (32 B) come from the 64-byte HKDF output together with K_perm (16 B).
Each hide operation encapsulates a new KEM secret (confirm this in the facade), so the keys are
fresh for every message.

Overhead (ML-KEM-768): header 1,099 B; body overhead 49 to 64 B (CBC, with padding) or 28 B (GCM);
about 2.2% of a 20 s clip's 51,652 B capacity. Quote the exact figures from scratch\overhead_table.py.

## 4.5 to 4.7 Audio design

Notation (from report/specs/notation_sheet.md): N = frame size, lo..hi = band limits, step = QIM step, K_perm, C = capacity.
Final values from E6: N ____, band ____ to ____, step ____, dither ____.

#### 4.5 DCT framing and band choice
- Samples are split into F = floor(n / N) frames of N samples, orthonormal DCT-II per frame.
- Embedding uses coefficients lo..hi-1 of each frame: (hi - lo) per frame, F * (hi - lo) in total.
- Capacity: C = floor(F * (hi - lo) / 8) bytes. 20 s clip at 44.1 kHz: ____ B (code), checked by scripts/eq_check.py.
- Why mid-band: low band is more audible, high band is more fragile (source ____). Selection evidence: E6 (e6_justification.md).

#### 4.6 QIM embedding and extraction
- Coefficient c, step D. v = c / D, q = round(v).
- Embed bit b: keep q if q mod 2 = b, else move to q+1 or q-1, whichever is nearer to v. New value q' * D.
- Extract: b = round(c' / D) mod 2. Blind: no original clip needed.
- Embedding distortion: mean squared shift per embedded coefficient = D^2 / 3 (derived; verify against eq_check_mse.csv: ratio ____).
- Rounding to int16 and dither (uniform +/-0.5) add noise of variance 1/6 (std 0.41) per sample.
- Bit error under additive Gaussian noise of std s on a coefficient: P = 2 Q(D / (2 s)). [compare with report Eq. 4.20: ____ same / different. Recomputed at final step ____ with measured noise ____ from real clips [Y3]]
- Header and body: header coefficients are sequential positions 0..8*header_len-1 (no key); body uses the keyed permutation with header positions removed.

#### 4.7 Keyed permutation and capacity budget
- pi = argsort of the AES-128-CTR keystream under K_perm (zero IV), read as uint64 values. Same key gives the same order; a different key gives a different order (test T7).
- Body positions = pi restricted to positions >= 8 * header_len, so the body cannot overwrite the header.
- Capacity budget: header = fixed 11 B + KEM ciphertext (1,088 B for ML-KEM-768); body = IV 16 + ciphertext + MAC 32 for CBC + HMAC. Header plus MAC is ____ % of capacity for a 20 s clip (capacity_table.csv).
- Report text mismatch to fix: Section 4.7 says 51,660 B; the plan says 51,652 B; the code gives 51,660 B raw. Final decision: ____ (explain the difference only if you have found it).

## 4.8 Test data

**[MISSING: 4.8 Test data, owner Uday]**

## 5.1 Implementation overview

| Layer | Files (dev-vaibhav branch) | Owner |
|---|---|---|
| Key | code/key_layer/ (selector, liboqs_backend, pure_backend, openssl_backend, bb84_sim, hybrid_x25519, modes, dk_storage, signing) | Vaibhav |
| Audio | code/audio_layer/audio_core.py | Yatharth |
| Container | code/container.py, container_header.py, container_crypto.py | Uday |
| Tool | code/facade_real.py, tool_cli_real.py, gui_real.py, pqc_stego_benchmark.py | Tarun |
| Benchmark | tools/harness.py, e1_key_exchange.py, e2_pipeline.py, e4_qber_sweep.py, merge_results.py, make_report_tables.py | Tarun, Vaibhav |
| Tests | tests/ (pytest) | all |

The facade hide(carrier, file, ek, level, mode) and extract(stego, dk) is the only entry point used by the CLI and the GUI, so the interface stayed fixed while the layers behind it changed. All paths use pathlib and all file I/O is binary. The code snippets quoted in 5.1 to 5.5 are copied from the frozen repository in Week 4 Day 1 (tools/extract_snippets.py).

## 5.2 and 5.3 Key and container code

**[MISSING: 5.2 and 5.3 Key and container code, owner Vaibhav, Uday]**

## 5.4 and 5.5 Audio implementation

#### 5.4 Audio layer implementation (Python 3.14, Windows, numpy, scipy)
- Module code/audio_layer/audio_core.py. Interface: embed_header, extract_header, embed_body, extract_body, capacity, check_fits, embed_all, free_body_bytes, max_file_bytes.
- Two phases: the receiver first reads a fixed-size prefix of the header, learns the level, then reads the full header and the body length, then reads the body with K_perm.
- The container as the audio layer sees it: header = magic PQCS, version, level, mode byte, KEM ciphertext, body length (11 B + ciphertext); body = IV + ciphertext + tag. pack returns a bit array; the audio layer takes bytes, so a bit/byte adapter sits in the facade (np.packbits / np.unpackbits).
- Algorithm 1 (hide, audio side): check_fits -> DCT frames -> QIM header at positions 0.. -> QIM body at keyed positions -> dither -> int16 rounding -> clipping guard -> write WAV only when complete.
- Algorithm 2 (extract, audio side): read header prefix -> decode header -> read body with K_perm -> hand bytes to unpack.
- Snippet [permutation, from audio_core.py]: ____ (paste the final perm_from_key)

#### 5.5 Dither, clipping guard and error handling
- Dither: uniform +/-0.5 added after the inverse DCT, before rounding. Switchable (dither=True/False); dither seed passed per call, so output does not depend on call order.
- Measured effect of dither on BER and PSNR (Week 2 Day 3 table, E6): ____
- Clipping guard: counts samples that would leave the int16 range after rounding; raises ClippingError and produces no output.
- Capacity check before embedding: PayloadTooLargeError, no partial output, no file written (T10).
- Embedded file written through a temporary file and renamed, so a failed write leaves no stego file.
- Limits: a one-sample trim changes the frame count, so the keyed permutation changes and extraction fails (E7).

## 5.6 BB84 simulator

**[MISSING: 5.6 BB84 simulator, owner Vaibhav]**

## 5.7 Command line and GUI

**CLI** (python code\tool_cli_real.py): keygen, hide, extract, capacity, selftest, qkd-keyfile. Options: --level 512|768|1024, --mode pqc|hybrid-x25519|hybrid-qkdsim, --gcm, --backend auto|liboqs|openssl|pure-python. The passphrase for dk is asked with a hidden prompt (at least 8 characters). A wrong key, a wrong passphrase, a flipped bit or a missing QKD key file ends with a plain error and no output file.

**GUI** (python code\gui_real.py): four Tkinter tabs. Keygen creates the receiver key pair, Hide and Extract run the facade with a mode selector and plain-language errors, Benchmark runs the experiments with a progress bar, live log, result tables and four-panel Matplotlib plots. The active ML-KEM back-end is shown in console, GUI and Excel, and a non-liboqs run is labelled "NOT the liboqs result". Screenshots (Benchmark, Keygen, Hide, Extract) are taken on Windows (code/gui_screenshots.py) and go to 5.7 or Appendix A.

T12 (GUI smoke test) and T13 (--selftest and --cli --quick exit 0) cover this layer.

![Figure 5.7: GUI tabs (Benchmark, Keygen, Hide, Extract), Windows](../figures/gui_four_tabs.png)

## 5.8 Benchmark harness

tools/harness.py runs --only E1,E2,E4 (and E5 to E9) with --machine and --merge. Each experiment starts a fresh python.exe through subprocess, takes an idle-process baseline first, then 3 warm-ups, then the trials. Windows uses spawn, so multiprocessing code sits under if __name__ == "__main__". tools/machine_spec.py records CPU, cores, RAM, Windows build, power plan and all software versions; tools/check_noise.py warns about battery power or a power plan other than High performance. Each run writes JSON under results\<member>\; tools/merge_results.py merges them into results\final_results.xlsx and final_results.json with the SHA-256 of every source file on the Summary sheet. JSON and Excel never contain secrets. tools/make_report_tables.py turns the workbook into the report tables.

## 6.1 Test summary

**[MISSING: 6.1 Test summary, owner Vaibhav]**

## 6.2 to 6.5 Benchmark results

All numbers: results\final_results.xlsx, one machine (Intel Core i5-12450H, 8 cores / 12 threads, 15.73 GiB, Windows 11 10.0.26300, Python 3.14.5, liboqs 0.16.0, High performance power plan). Headline rows are liboqs.

#### 6.2 Experimental set-up
Set-up and method as in 3.7. E1 used 100 trials per row, E2 30 trials per cell, E4 30 trials per QBER point. E1, E2 and E4 ran on 2026-12-08 on the same machine. Back-end for every result: liboqs unless a row says pure-Python (validation only) or OpenSSL (not headline).

#### 6.3 Key exchange (E1)

| Scheme (liboqs) | keygen (ms) | encaps (ms) | decaps (ms) | total (ms) | sd (ms) |
|---|---|---|---|---|---|
| ML-KEM-512 | 0.114 | 0.138 | 0.172 | 0.424 | 0.034 |
| ML-KEM-768 | 0.174 | 0.203 | 0.246 | 0.622 | 0.053 |
| ML-KEM-1024 | 0.244 | 0.278 | 0.322 | 0.844 | 0.022 |
| X25519 + ML-KEM-768 | 0.202 | 0.257 | 0.291 | 0.750 | 0.015 |
| BB84-sim | - | - | - | 0.718 | 0.305 |
| Hybrid (ML-KEM-768 + BB84-sim) | 0.198 | 0.218 | 0.258 | 1.499 | 0.273 |

ML-KEM-768 total is 0.622 ms with liboqs against 8.770 ms with the pure-Python back-end, about 14 times slower, which is why pure-Python is validation only. Sizes match FIPS 203: ML-KEM-768 public key 1,184 B, ciphertext 1,088 B; ML-KEM-1024 1,568 B each; ML-KEM-512 800 B and 768 B. Caveat: liboqs rows create a new liboqs context per call.

#### 6.4 End-to-end pipeline (E2)
Total time per run is 129 to 150 ms for all four schemes and all five payloads, dominated by embedding (81 to 93 ms) and extraction (47 to 56 ms). Key exchange takes 0.71 to 0.98 ms (PQC) and 1.56 to 1.69 ms (Hybrid). Latency share rho = T_kx / T_total: PQC-768 0.0049 to 0.0056, PQC-1024 0.0065 to 0.0075, QKD-sim 0.0057 to 0.0072, Hybrid 0.0105 to 0.0126. BER is 0 in all 20 cells. PSNR falls from 94.4 dB (1 KiB) to 84.4 dB (32 KiB) for PQC-768.

#### 6.5 Communication and memory overhead
Wire bytes per session: ML-KEM-512 1,568 B; ML-KEM-768 2,272 B (13.87% of a 16 KiB payload); ML-KEM-1024 3,136 B (19.14%); X25519 + ML-KEM-768 2,336 B; BB84-sim 648 B (3.96%); Hybrid 2,920 B (17.82%). PQC therefore sends about 3.5 times the BB84 classical bytes. Memory (E1, process level): liboqs ML-KEM-768 delta 0.20 MiB on a 48.3 MiB baseline; pure-Python baseline is lower (39.6 MiB) because liboqs is not loaded; BB84-sim delta 0.88 MiB; Hybrid 1.80 MiB. tracemalloc shows 9.8 KiB for liboqs ML-KEM-768 and 233.4 KiB for pure-Python because it sees only the Python heap. In E2 the process delta is 5.1 to 7.6 MiB for all schemes and the tracemalloc peak is about 33 MiB, dominated by the audio buffers, not by key exchange.

## 6.6 Imperceptibility

Data: e5_summary.csv, e5_raw.csv, e6_step_summary.csv, eq420_recompute.csv, eq_check_mse.csv. Step ____, N 1024 (or final), band ____ to ____, dither ____.
- Setup: 3 speech + 3 music clips, 20 s, 44.1 kHz mono 16-bit; per trial a random 1,099 B header + 16 KiB body, random K_perm and dither seed.
- Result: SNR mean ____ to ____ dB; PSNR mean ____ to ____ dB; sd across trials ____. BER: ____ errors in ____ trials.
- Speech vs music: ____
- Distortion model: measured MSE ____ vs predicted D^2/3 model ____ (ratio ____).
- Noise margin (Eq. 4.20 recomputed): measured sigma ____ LSB; margin D/2 = ____; P_err = ____ (Gaussian assumption).
- Step selection (E6): smallest step with BER 0 on all clips ____.
- Limits: PSNR and SNR are objective only; no PESQ or listening test: ____. Payload fixed at 16 KiB.

## 6.7 BB84 QBER

**[MISSING: 6.7 BB84 QBER, owner Vaibhav]**

## 6.8 Ablation

**[MISSING: 6.8 Ablation, owner Uday]**

## 6.9 Robustness

Data: e7_summary.csv, e7_raw.csv. Step ____, 6 clips, one embed per clip.

| Attack | BER mean | BER min..max | Clips with BER 0 |
|---|---|---|---|
| none | ____ | ____ | ____ |
| white noise 0.5 / 1 / 2 / 4 / 8 / 16 LSB | ____ | ____ | ____ |
| trim start (1 sample, 1024 samples) | ____ | ____ | ____ |
| trim end (100 samples, 1 s) | ____ | ____ | ____ |
| trim 1 s then pad to original length | ____ | ____ | ____ |
| resample 22.05 kHz and back / 48 kHz and back | ____ | ____ | ____ |
| MP3 320 / 192 / 128 kbit/s | ____ | ____ | ____ |

- Noise: extraction survives up to ____ LSB; breaks at ____.
- Trimming: the frame count F changes, so the keyed permutation changes. Trim-then-pad recovers the data: ____.
- Resampling and MP3: ____ (aligned vs unaligned: ____).
- QIM at this step is fragile; it targets lossless channels (WAV). Expected, reported as a limitation.
- Not tested: other codecs, filtering, amplitude scaling, time stretching.

## 6.10 Hide / extract and integrity

**[MISSING: 6.10 Hide / extract and integrity, owner Uday]**

## 6.11 Discussion

**What the results show.** ML-KEM-768 with liboqs finishes a full key exchange in 0.622 ms (E1) and adds 0.5 to 0.6% of the end-to-end pipeline time (E2, rho = 0.0049 to 0.0056). The pipeline takes 129 to 150 ms, almost all of it embedding and extraction in the audio layer. Extraction is lossless: BER is 0 in every E2 cell. Key exchange is therefore a very small part of the latency, and the argument for PQC is not speed over the BB84 simulation. The BB84 simulation is also fast (0.718 ms) because it is classical code.

**What PQC costs.** PQC sends more bytes than the BB84 classical channel: 2,272 B for ML-KEM-768 (public key 1,184 B + ciphertext 1,088 B) against 648 B for BB84-sim in E1, about 3.5 times as much, and 13.87% of a 16 KiB payload against 3.96%. Only the 1,088 B ciphertext is embedded; the public key travels in advance. Container v1 adds 1,163 B for a 1 KiB payload (header 1,099 B, IV, padding and a 32 B tag), 2.25% of a 20 s clip's capacity (E8).

**What PQC gives.** No quantum hardware, no distance limit and a software deployment that runs on an ordinary Windows machine, with a NIST standard (FIPS 203). The sourced QKD note (hardware, distance, deployment) replaces the earlier qualitative argument here: [insert merged QKD note paragraph]. Position papers by national agencies conclude that QKD currently suits only niche use cases and that PQC can be deployed on classical hardware.

**Back-ends.** Only liboqs rows are headline. Pure-Python is about 14 times slower and not constant-time; OpenSSL rows are not headline. liboqs rows create a new context per call, so liboqs against OpenSSL is not a pure library comparison.

**Hybrid.** Hybrid (ML-KEM-768 + BB84-sim) costs 1.499 ms (E1) and rho 0.0105 to 0.0126, and puts 2,920 B on the wire. It is a benchmark scheme; hybrid-qkdsim in the tool reads a simulated key file. A simulation is never described as quantum security.

**BB84-sim.** E4: success rate 100% up to 9% QBER, 90% at 11% and 0% at 13%, so the simulator aborts near the usual threshold of about 11%. This is a property of the simulation.

**Limits.** One Windows machine, no Linux or embedded test; no authentication from key exchange alone; QIM breaks under MP3, resampling and trimming; fixed plaintext magic in the header; key wiping is best effort in Python.

## 6.12a Threat model and authentication

**[MISSING: 6.12a Threat model and authentication, owner Vaibhav]**

## 6.12b Detectability

Data: results/week3/yatharth/e9_results.csv, e9_offset_hist.png, e7_summary.csv. Step ____, 6 clips, one trial each, fixed seed.

#### What is hidden and where
Header (1,099 B for ML-KEM-768) is embedded at fixed, sequential coefficient positions with no key. Body is embedded at positions chosen by a keyed permutation (K_perm, from the KEM secret). Both use QIM on mid-band DCT coefficients (frame 1024, coefficients 32 to 512).

#### Statistical tests (E9)
- Parity of round(coeff/step), cover vs stego at 10, 30, 63% of capacity: Cramer's V ____ to ____ (largest at ____). Reading: ____
- Distance of coeff/step to the nearest integer (lattice offset): share of coefficients in the first bin, cover ____ vs stego ____ at 63%. Reading: ____
- Header region only (first 8,792 coefficients): Cramer's V ____ (offset), first-bin share cover ____ vs stego ____. Reading: ____
- Speech vs music: ____

#### The fixed header and its magic value
- The header begins with the plaintext magic PQCS at a fixed position, embedded without a key.
- Reading 4 bytes at that position with the true step returned PQCS on ____ of ____ stego files and on ____ of 6 cover files.
- With the step off by one (step - 1, step + 1) it returned PQCS on ____ and ____ of ____ stego files.
- So an observer who knows the format and the step can confirm a stego file in one read. The step is a public parameter of the format, not a secret. This is a limitation of container v1. (Design alternatives: drop the plaintext magic, or send the KEM ciphertext as a separate file, as the plan notes.)

#### What this does and does not show
- Tests used: parity and lattice-offset chi-square only. No machine-learning steganalysis, no audio-specific detector. ____
- One trial per clip and fraction, fixed seed and fixed step. Not a general guarantee of undetectability.
- Dither: ____ (state whether it changes the offset statistic; if not measured, say not measured).

#### Robustness context (E7, one line per attack; details in 6.9)
Noise ____ ; trimming ____ ; resampling ____ ; MP3 ____. Trimming breaks extraction even for a few samples because the permutation depends on the frame count.

#### Limitations
QIM is fragile to heavy processing. Container v1 is detectable by design through its fixed header. Results are from Windows machines only.

## 6.12c Integrity and implementation security

**[MISSING: 6.12c Integrity and implementation security, owner Uday]**

## 6.12d Deployment limits

**Overhead.** Container v1 adds a fixed header of 1,099 B (magic, version, level, mode byte, ML-KEM-768 ciphertext of 1,088 B, payload length) and, in the body, a 16 B IV, up to 16 B of padding and a 32 B HMAC-SHA256 tag. For a 1 KiB payload that is 1,163 B in total, or 2.25% of the 51,660 B capacity of a 20 s clip (E8, sheet E8_Container). In E2 a 1 KiB payload uses 4.2% of capacity with ML-KEM-768 and a 32 KiB payload 65.7%. Only the ciphertext is embedded; the receiver's 1,184 B public key is shared in advance, so the PQC key exchange is 2,272 B in total.

**Where the limits are.**
- Windows only: all results come from one Windows 11 laptop with Python 3.14.5. No Linux, no embedded device and no second machine was tested.
- Headline numbers come from liboqs 0.16.0. The pure-Python ML-KEM is for validation only and is not constant-time. OpenSSL rows are not headline.
- The liboqs rows create a new liboqs context per call, so liboqs against OpenSSL is not a pure library comparison.
- The header has a fixed plaintext magic value, so a stego file can be recognised as one (see 6.12b).
- Embedding is fragile: MP3, resampling and trimming break it (see 6.9).
- Key exchange alone does not authenticate the receiver; the ML-DSA demo signs the public key (see 6.12a).
- Wiping keys from memory is best effort in Python (see 6.12c).
- BB84 is a classical simulation. hybrid-qkdsim reads K_QKD from a simulated key file. Nothing here is quantum security.
- Memory: tracemalloc sees only the Python heap. The process-level peak (psutil peak_wset) and the idle baseline show native liboqs memory.

## 7 Conclusion and future work

#### 7.1 Conclusion

The project built a software-only key exchange for audio steganography. A receiver's ML-KEM key pair gives a shared secret; HKDF turns it into a 64 B key block (K_AES, K_perm, K_MAC); the file is encrypted with AES-128-CBC and authenticated with HMAC-SHA256, then hidden in a 16-bit WAV with a keyed permutation and QIM on DCT mid-band coefficients. Three modes are available: pqc, hybrid-x25519 and hybrid-qkdsim (the last reads a simulated key file and is a simulation, not quantum security).

What the measurements show (liboqs 0.16.0, one Windows 11 laptop, Python 3.14.5; source: final_results.xlsx):
- ML-KEM-768 key exchange takes 0.622 ms (100 trials); the pure-Python back-end takes 8.770 ms, about 14 times longer, so it is used only for validation.
- A full hide-and-extract run takes 129 to 150 ms for 1 to 32 KiB payloads. Key exchange is 0.49 to 0.56% of that time for PQC-768 (latency share rho), so the pipeline time is dominated by the audio layer.
- Extraction is lossless in all 20 E2 cells (BER 0).
- PQC puts more bytes on the wire than the BB84 classical channel: 2,272 B for ML-KEM-768 against 648.9 B for the simulation (2,048 qubits, 2% QBER), about 3.5 times. Its advantage is that it needs no quantum hardware, has no distance limit and deploys as software.
- Container v1 adds 1,163 B for a 1 KiB payload (header 1,099 B, IV, padding and a 32 B tag), 2.25% of a 20 s clip's capacity (51,660 B) (E8).

#### 7.2 Limitations

- All timing results come from one Windows laptop; no Linux, no other Windows machine and no embedded device was tested.
- The embedding fails under MP3 compression, resampling and trimming (E7). QIM at this step size is meant for lossless channels.
- The container header has a fixed plaintext magic value, so a stego file can be recognised (E9, 6.12b). Only statistical tests were used; no learned detector was tried.
- Key exchange alone does not authenticate the receiver. Signing the public key (ML-DSA, FIPS 204) is shown as a demonstration only.
- The pure-Python ML-KEM is not constant-time, and wiping keys from memory is best effort in Python.
- The BB84 part is a classical simulation. Its byte count depends on the number of qubits and the QBER.
- liboqs rows create a new liboqs context per call, so liboqs against OpenSSL is not a pure library comparison.

#### 7.3 Future work

- Test on a second Windows machine, on Linux and on an embedded device; repeat E1 and E2 there.
- Hide the header: send the ciphertext as a separate file, or embed it at keyed positions.
- Make embedding robust to lossy codecs with error-correcting codes or a different transform.
- Train a learned steganalysis detector (CNN) on a public audio dataset.
- Add a QKD-provider interface so a real QKD device could replace the simulator.
- Add signed public keys as part of the tool and run the authentication check by default.

#### 7.4 Items removed because they are done (T7)

The old Sections 7.2 and 7.3 are not in the repository. Compare this table with them and delete every matching item from both lists:

| Item | Done by | Evidence |
|---|---|---|
| Integrity (MAC) for the ciphertext | container layer | HMAC-SHA256, tests T5, T6 |
| Evaluation on real audio clips | audio layer | E5, 6 clips, results\week3\yatharth |
| Robustness measurements | audio layer | E7 |
| Statistical steganalysis | audio layer | E9 |
| AES-GCM option | container layer | --gcm flag, E8 |
| X25519 + ML-KEM hybrid | key layer | hybrid-x25519 mode |
| ML-DSA authentication demo | key layer | tools\mldsa_demo.py |
| liboqs back-end and back-end selector | key layer | --backend flag, T2 |
| Process-level memory (psutil) and baseline | tool layer | E1, E2 columns |
| GUI with Keygen, Hide, Extract, Benchmark tabs | tool layer | Section 5.7, T12 |

## Appendix A Commands

#### A.1 Install
```
git clone https://github.com/tarunsaxena2/PQC-Final
cd PQC-Final
py -3.14 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

#### A.2 liboqs-python
`requirements.txt` installs liboqs-python 0.16.0.2; it builds liboqs on the first import and needs Git, CMake and Visual Studio C++ Build Tools (open the "x64 Native Tools Command Prompt for VS 2022" for the first import).
```
python -c "import oqs; print(oqs.oqs_version())"
python -c "import oqs; print(oqs.get_enabled_kem_mechanisms())"
```
Manual build, only if pip fails (flags from plan v7; confirm with the key-layer owner's build log): `-DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE`, add `-DOQS_USE_OPENSSL=OFF` if OpenSSL headers are missing, enable the ML-DSA algorithms, put oqs.dll on PATH or set OQS_INSTALL_PATH. Record the exact liboqs version and flags.

#### A.3 Tests and self-test
```
python -m pytest tests -q
python code\tool_cli_real.py selftest
python code\pqc_stego_benchmark.py --selftest
python code\pqc_stego_benchmark.py --cli --quick
```

#### A.4 Tool, three modes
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

#### A.5 GUI and dashboard
```
python code\gui_real.py
pip install -r requirements_dashboard.txt
python code\tool_cli_real.py dashboard            # or: python code\pqc_stego_benchmark.py --dashboard
streamlit run dashboard\app.py                    # http://localhost:8501
```
The dashboard needs streamlit and plotly wheels for your Python 3.14.x; if there are none, skip it.

#### A.6 Reproduce the results
```
python tools\machine_spec.py --machine my-laptop
python tools\harness.py --only E1,E2,E4 --machine my-laptop --merge
python tools\check_noise.py results\vaibhav\e1_*.json results\vaibhav\e2_*.json
python tools\make_report_tables.py
python scripts\verify_claims.py results\final_results.xlsx report\claims\claims_register_tarun_rows_with_cells.csv
```
Plug in the charger and use the High performance power plan for timing runs.

#### A.7 Package
```
tools\build_exe.bat          # optional: PyInstaller .exe, test it on a clean Windows account
```

## Appendix B Workbook map

Built 2026-12-10 13:27:57 from the files below; the first 16 hex digits of each SHA-256 are on the Summary sheet.

| Sheet | Rows | Content | Source file | SHA-256 (16) |
|---|---|---|---|---|
| Summary | - | machine, versions, source hashes | - | - |
| KeyExchange | 13 | E1 key exchange | results\vaibhav\e1_vaibhav-laptop_20261208.json | bc0fdd208e6ca04e |
| Pipeline | 20 | E2 end-to-end pipeline | results\vaibhav\e2_vaibhav-laptop_20261208.json | 1038e347b9554063 |
| Pipeline_Raw_Trials | 600 | E2, one row per trial | same file | same |
| QBER_Sweep | 10 | E4 BB84 QBER sweep | results\vaibhav\e4_vaibhav-laptop_20261208.json | b842640eaa40d038 |
| E5_Imperceptibility | 6 | E5 imperceptibility | results\week3\yatharth\e5_summary.csv | 6dd37300cb644c7e |
| E6_StepSweep | 18 | E6 QIM step sweep | results\week3\yatharth\e6_step_summary.csv | 55999c396705ce21 |
| E7_Robustness | 22 | E7 robustness | results\week3\yatharth\e7_summary.csv | cd86a3c5e40ba9a0 |
| E8_Container | 20 | E8 hide / extract round trip | results\e8_container_prototype.csv | 19fb23110de6d807 |
| E9_Steganalysis | 18 | E9 steganalysis | results\week3\yatharth\e9_results.csv | cce6fbd6d47d670e |

E3 (ablation) has no sheet in this workbook unless the owner adds one. No secrets are stored in any sheet.

## Appendix C Plagiarism report

**[MISSING: Appendix C Plagiarism report, owner Uday]**

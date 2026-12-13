# Benchmark plan (one page) - Tool and Benchmark layer, plan v7

Owner: Tarun. Windows 10/11 64-bit only, Python 3.14, PowerShell/cmd only. Status: DRAFT for the Week 1 Day 5 talk.

## 1. Scope tiers (V7-7)
- **Sir's core:** E1 key exchange, E2 end-to-end pipeline, E4 BB84 QBER sweep, E8 hide/extract round trip (tool), QKD note, honest comparison table.
- **Extras:** E3 ablation, E5 imperceptibility, E6 step-size sweep, E7 robustness, E9 steganalysis.
- **Cut order if behind:** E9, then E7, then depth of E5/E6. Core items are never late because of extras.

## 2. Rules for every number
- Headline numbers come from the liboqs back-end only. Pure-Python or cryptography-ML-KEM results are labelled with the back-end and never the headline (V7-1). Today liboqs is not installed, so today's runs are not liboqs results.
- Fresh python.exe per experiment (subprocess), 3 warm-ups, time.perf_counter, 30+ trials (pure-Python at least 10).
- Timing runs only in the booked window on the frozen timing machine; quality experiments on each member's own machine.
- Every result sheet records Python, liboqs, cryptography, numpy, scipy, psutil versions and the machine spec (V7-9).
- No secrets in logs, Excel or JSON. Every report number is traced in the claims register.

## 3. E2 scheme list (fixed, T1)
QKD (BB84-sim), PQC (ML-KEM-768), PQC (ML-KEM-1024), Hybrid (ML-KEM-768 + BB84-sim), each at 1, 4, 8, 16, 32 KiB. The current script already has these four schemes and these default sizes. Gaps: trials, rho, wire percent, memory method.

## 4. Metrics per experiment
| Exp | Metrics | Trials | Status in script |
|---|---|---|---|
| E1 | keygen, encaps, decaps, total ms; key and ciphertext sizes; B_PQC and B_QKD bytes (Eq. 6.2); memory | 30+ per row | time, sizes, bytes exist; memory partial |
| E2 | time per stage; rho = T_kx / T_total; wire bytes; wire % of payload; PSNR; BER; peak memory with baseline delta | 30+ (memory over 10+ runs) | stages, bytes, PSNR, BER exist; rho, wire %, baseline missing |
| E4 | BB84 time, sifted, leaked, classical bytes, sessions, success rate per QBER | 30+ per point | columns exist; trial count low |
| E8 | round trip incl. header + MAC overhead; CBC+HMAC vs AES-GCM; tamper and wrong-key behaviour; all three modes | per Uday | not in script |
| E3, E5 to E7, E9 | as in plan section 6 | 30 where stated | E3 exists; E5 to E9 not |

## 5. Memory method (V7-6)
tracemalloc sees only the Python heap, so native ML-KEM looks smaller than it is. Also record the process-level peak (psutil memory_info().peak_wset) in E1 and E2, an idle-process baseline per scheme, and report the delta with the raw value. liboqs C memory shows only in the process-level figure.

## 6. Honest comparison (V7-4, V7-5)
PQC puts more bytes on the wire than the BB84 classical channel (ML-KEM-768: public key 1,184 B + ciphertext 1,088 B = 2,272 B; only the ciphertext is embedded). Its advantage is no quantum hardware, no distance limit, software deployment. Key exchange is a small part of pipeline latency: state the share from the final run only. Never call a simulation quantum security. The BB84 byte figure in the quick run (about 946 B) differs from the old report (about 739 B): define B_QKD and use the final-run value.

## 7. Open items for the Day 5 talk
Trial counts in GUI/CLI defaults; one capacity figure (console vs sheet differ by 8 B); machine choice (see timing_machine_proposal.md); sir's deadline and deliverables still to ask.

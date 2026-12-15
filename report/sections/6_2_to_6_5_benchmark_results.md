# 6.2 to 6.5 Benchmark results (titles to confirm)

All numbers: results\final_results.xlsx, one machine (Intel Core i5-12450H, 8 cores / 12 threads, 15.73 GiB, Windows 11 10.0.26300, Python 3.14.5, liboqs 0.16.0, High performance power plan). Headline rows are liboqs.

## 6.2 Experimental set-up
Set-up and method as in 3.7. E1 used 100 trials per row, E2 30 trials per cell, E4 30 trials per QBER point. E1, E2 and E4 ran on 2026-12-08 on the same machine. Back-end for every result: liboqs unless a row says pure-Python (validation only) or OpenSSL (not headline).

## 6.3 Key exchange (E1)

| Scheme (liboqs) | keygen (ms) | encaps (ms) | decaps (ms) | total (ms) | sd (ms) |
|---|---|---|---|---|---|
| ML-KEM-512 | 0.114 | 0.138 | 0.172 | 0.424 | 0.034 |
| ML-KEM-768 | 0.174 | 0.203 | 0.246 | 0.622 | 0.053 |
| ML-KEM-1024 | 0.244 | 0.278 | 0.322 | 0.844 | 0.022 |
| X25519 + ML-KEM-768 | 0.202 | 0.257 | 0.291 | 0.750 | 0.015 |
| BB84-sim | - | - | - | 0.718 | 0.305 |
| Hybrid (ML-KEM-768 + BB84-sim) | 0.198 | 0.218 | 0.258 | 1.499 | 0.273 |

ML-KEM-768 total is 0.622 ms with liboqs against 8.770 ms with the pure-Python back-end, about 14 times slower, which is why pure-Python is validation only. Sizes match FIPS 203: ML-KEM-768 public key 1,184 B, ciphertext 1,088 B; ML-KEM-1024 1,568 B each; ML-KEM-512 800 B and 768 B. Caveat: liboqs rows create a new liboqs context per call.

## 6.4 End-to-end pipeline (E2)
Total time per run is 129 to 150 ms for all four schemes and all five payloads, dominated by embedding (81 to 93 ms) and extraction (47 to 56 ms). Key exchange takes 0.71 to 0.98 ms (PQC) and 1.56 to 1.69 ms (Hybrid). Latency share rho = T_kx / T_total: PQC-768 0.0049 to 0.0056, PQC-1024 0.0065 to 0.0075, QKD-sim 0.0057 to 0.0072, Hybrid 0.0105 to 0.0126. BER is 0 in all 20 cells. PSNR falls from 94.4 dB (1 KiB) to 84.4 dB (32 KiB) for PQC-768.

## 6.5 Communication and memory overhead
Wire bytes per session: ML-KEM-512 1,568 B; ML-KEM-768 2,272 B (13.87% of a 16 KiB payload); ML-KEM-1024 3,136 B (19.14%); X25519 + ML-KEM-768 2,336 B; BB84-sim 648 B (3.96%); Hybrid 2,920 B (17.82%). PQC therefore sends about 3.5 times the BB84 classical bytes. Memory (E1, process level): liboqs ML-KEM-768 delta 0.20 MiB on a 48.3 MiB baseline; pure-Python baseline is lower (39.6 MiB) because liboqs is not loaded; BB84-sim delta 0.88 MiB; Hybrid 1.80 MiB. tracemalloc shows 9.8 KiB for liboqs ML-KEM-768 and 233.4 KiB for pure-Python because it sees only the Python heap. In E2 the process delta is 5.1 to 7.6 MiB for all schemes and the tracemalloc peak is about 33 MiB, dominated by the audio buffers, not by key exchange.

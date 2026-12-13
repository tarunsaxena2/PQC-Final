# Metric list and issue-log columns (proposal to agree on Week 1 Day 5)

## Metrics
| Group | Metric | Experiment |
|---|---|---|
| Key exchange | keygen ms, encaps ms, decaps ms, total ms (mean and sd), public key / secret key / ciphertext bytes | E1 |
| Bytes | B_PQC, B_QKD (Eq. 6.2), wire bytes, wire % of payload | E1, E2 |
| Pipeline | time per stage (kx, kdf, aes, embed, extract), total ms, latency share rho = T_kx / T_total | E2 |
| Memory | tracemalloc peak, psutil peak_wset, idle baseline, delta (raw value also kept) | E1, E2 |
| Audio quality | SNR, PSNR, BER | E2, E5, E6 |
| Ablation | entropy, locality, PSNR | E3 |
| BB84 | time, sifted, leaked, classical bytes, sessions, success rate by QBER | E4 |
| Tool | round trip, header + MAC overhead, CBC+HMAC vs GCM, tamper and wrong-key outcome | E8 |
| Robustness / steganalysis | BER after noise, trim, resample, MP3; parity histogram chi-square | E7, E9 |
| Always recorded | back-end (liboqs / cryptography / pure-Python), versions of Python, liboqs, cryptography, numpy, scipy, psutil, machine spec | all |

Trials: 30+ (pure-Python 10+), 3 warm-ups. Memory over 10+ runs.

## Issue-log columns (already in results\issue_log.csv)
ID, date, reporter, module, description, severity, owner, status

Values used so far: module = tool / key / audio / container; severity = low / medium / high; status = open (proposal: open, fixed, closed).
Daily status sheet: date, member, status (done / doing / blocked), note.

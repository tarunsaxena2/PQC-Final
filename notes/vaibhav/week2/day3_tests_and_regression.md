# Week 2 Day 3: tests T1, T2, T3, T4, T16 and the simulator regression log

| Test | File | What it checks |
|---|---|---|
| T1 | `tests/test_t1_key_agreement.py` | key agreement and FIPS 203 sizes at 512 / 768 / 1024 on every available back-end |
| T2 | `tests/test_t2_cross_backend.py` | sizes on every back-end; same public key from the same 64-byte seed (pure vs OpenSSL); cross-decapsulation both ways for 768 and 1024 (pure vs OpenSSL, liboqs vs pure, liboqs vs OpenSSL) |
| T3 | `tests/test_t3_implicit_rejection.py` | a corrupted ciphertext gives a different secret and no exception |
| T4 | `tests/test_t4_hkdf.py` | HKDF determinism and key separation; 64 B output; hybrid input `ss || K_QKD`; mode helper |
| T16 | `tests/test_t16_bb84.py` | agreement with no eavesdropper; QBER rises (about 0.25) and the session aborts with one; sifting; QBER sampling; reconciliation; verification tag; privacy amplification; retries |

Tests that need liboqs or OpenSSL skip themselves if the back-end is missing, and say so. On your machine liboqs is present, so the liboqs cross-checks run.

Run: `python -m pytest tests -q`, and the regression log:
```
python tools\run_bb84_regression.py
```
It writes `notes\vaibhav\week2\bb84_regression_log.txt`. The log is a simulator check, not report data; the report's E4 numbers come from the Week 3 run.

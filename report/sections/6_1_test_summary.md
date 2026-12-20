# 6.1 Test summary

Correctness tests ran before any benchmark and all of them are run with pytest on Windows. Table 6.1 lists them by the identifiers of the test plan. The key-layer rows (T1 to T4, T16) were run against liboqs; the pure-Python and OpenSSL back-ends are compared with liboqs in T1 and T2. Rows T17 to T19 cover container v2 (round trip, tamper rejection, header-parser fuzzing); the V8 row covers the Week 5 key layer (key schedule v2, per-mode keys, ML-DSA sender authentication with key pinning, key and nonce reuse).

**Table 6.1: Test summary**

| ID | What it checks | Layer / back-end | Tests passed | Result |
|---|---|---|---|---|
| T1 | Key agreement at ML-KEM-512 / 768 / 1024 | key layer: liboqs, OpenSSL, pure-Python | 8 of 8 | PASS |
| T2 | Cross-back-end agreement, FIPS 203 sizes, same public key from the same seed, cross-decapsulation | key layer | 11 of 11 | PASS |
| T3 | Implicit rejection: a corrupted ciphertext gives a different secret, no exception | key layer | 24 of 24 | PASS |
| T4 | HKDF determinism, key separation, 64 B output, hybrid input | key layer | 6 of 6 | PASS |
| T5 | AES round trip: 0, 1, 15, 16, 17 B and 1 MiB | container | 16 of 16 | PASS |
| T6 | Tamper detection: one flipped bit is rejected | container | 6 of 6 | PASS |
| T7, T8 | Permutation valid, key-dependent, deterministic; QIM embed / extract round trip | audio layer | 22 of 22 | PASS |
| T9 | 16-bit WAV save and read back: BER = 0 | audio layer | 6 of 6 | PASS |
| T10 | Payload too large: clear error, no partial output | audio layer | 9 of 9 | PASS |
| T11 | Wrong key / wrong passphrase / missing QKD key file fails cleanly | container + facade | 9 of 9 | PASS |
| T12 | GUI smoke test (keygen, hide, extract, benchmark tab) | tool layer | 3 of 5 (2 skipped) | PASS |
| T13 | --selftest and --cli --quick exit 0 | tool layer | 2 of 2 | PASS |
| T14 | Header round trip (v1: magic, version, level, mode byte, ciphertext, length) | container | 19 of 19 | PASS |
| T15 | Clean install on a fresh Windows account (manual) | manual: tools\clean_install_test.bat | - | manual (log in results/vaibhav/) |
| T16 | BB84-sim: agreement, QBER rise with an eavesdropper, sifting, sampling, reconciliation, tag, privacy amplification, retries | key layer | 9 of 9 | PASS |
| T17 to T19 | Container v2: round trip, tamper rejection, header-parser fuzzing | container v2 | 97 of 97 | PASS |
| T20, T21 (audio v2) | Header position, low-payload policy, input validation | audio layer v2 | 10 of 10 | PASS |
| V8 | Key schedule v2, per-mode keys, ML-DSA sender authentication and pinning, key and nonce reuse, size model | key layer v2 | 139 of 141 (2 skipped) | PASS |
| Tool | Facade, CLI and GUI layers (v1 and v2), dashboard | tool layer | 113 of 117 (4 skipped) | PASS |
| Bench | Benchmark harness, report tables, workbook, noise check, security checks | tool layer | 52 of 52 | PASS |

Total automated tests in this run: 569 (561 passed, 8 skipped, 0 failed). Environment: Windows-11-10.0.26300-SP0, Python 3.14.5, liboqs 0.16.0. 

Skipped tests are not failures: they are tests that do not apply on the machine or to a parameter set (for example the X25519 hybrid exists for ML-KEM-768 only, and the GUI smoke test needs a display). T15 is a manual test: a clean install on a fresh Windows account, run by a different team member than the author of the README; its log is `results/vaibhav/t15_v2_log.txt`.

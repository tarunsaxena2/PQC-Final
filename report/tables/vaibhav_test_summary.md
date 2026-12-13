# Test summary (T1 to T16)

| ID | What it checks | Layer / back-end | Tests passed | Result |
|---|---|---|---|---|
| T1 | Key agreement at ML-KEM-512 / 768 / 1024 | key layer: liboqs, OpenSSL, pure-Python | 8 of 8 | PASS |
| T2 | Cross-back-end agreement, FIPS 203 sizes, same public key from the same seed, cross-decapsulation | key layer | 11 of 11 | PASS |
| T3 | Implicit rejection: corrupted ciphertext gives a different secret, no exception | key layer | 24 of 24 | PASS |
| T4 | HKDF determinism, key separation, 64 B output, hybrid input | key layer | 6 of 6 | PASS |
| T5 | AES-CBC round trip: 0, 1, 15, 16, 17 B and 1 MiB | container | 16 of 16 | PASS |
| T6 | Tamper detection: one flipped bit is rejected | container | 4 of 4 | PASS |
| T7, T8 | Permutation valid, key-dependent, deterministic; QIM embed / extract round trip | audio layer | 15 of 15 | PASS |
| T9 | 16-bit WAV save and read back: BER = 0, dither on and off | audio layer | 6 of 6 | PASS |
| T10 | 'Payload too large' error with no partial output | audio layer | 9 of 9 | PASS |
| T11 | Wrong key / wrong passphrase fails cleanly; missing QKD key file fails cleanly | container + facade | 34 of 35 (1 skipped) | PASS |
| T12 | GUI smoke test (keygen, hide, extract, benchmark tab) | tool layer | 3 of 4 (1 skipped) | PASS |
| T13 | --selftest and --cli --quick exit 0 | tool layer | 2 of 2 | PASS |
| T14 | Header round trip (magic, version, level, mode byte, ciphertext, length) | container | 19 of 19 | PASS |
| T15 | Clean install on a fresh Windows account with pinned requirements | manual: tools\clean_install_test.bat | - | manual |
| T16 | BB84-sim: agreement, QBER rise with an eavesdropper, sifting, sampling, reconciliation, tag, privacy amplification, retries | key layer | 9 of 9 | PASS |

Total automated tests in this run: 298.

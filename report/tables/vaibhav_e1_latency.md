# E1 key-exchange latency

| Scheme | Back-end | keygen (ms) | encaps (ms) | decaps (ms) | total mean (ms) | total sd (ms) | trials |
|---|---|---|---|---|---|---|---|
| ML-KEM-512 | liboqs (headline) | 0.114 | 0.138 | 0.172 | 0.424 | 0.034 | 100 |
| ML-KEM-512 | pure-Python (validation only) | 1.300 | 1.809 | 2.547 | 5.656 | 0.190 | 100 |
| ML-KEM-768 | liboqs (headline) | 0.174 | 0.203 | 0.246 | 0.622 | 0.053 | 100 |
| ML-KEM-768 | OpenSSL (not headline) | 0.135 | 0.045 | 0.161 | 0.341 | 0.025 | 100 |
| ML-KEM-768 | pure-Python (validation only) | 2.192 | 2.791 | 3.787 | 8.770 | 0.261 | 100 |
| ML-KEM-1024 | liboqs (headline) | 0.244 | 0.278 | 0.322 | 0.844 | 0.022 | 100 |
| ML-KEM-1024 | OpenSSL (not headline) | 0.194 | 0.062 | 0.215 | 0.471 | 0.038 | 100 |
| ML-KEM-1024 | pure-Python (validation only) | 3.265 | 3.988 | 5.286 | 12.539 | 0.446 | 100 |
| X25519+ML-KEM-768 | liboqs (headline) | 0.202 | 0.257 | 0.291 | 0.750 | 0.015 | 100 |
| X25519+ML-KEM-768 | OpenSSL (not headline) | 0.172 | 0.107 | 0.220 | 0.499 | 0.057 | 100 |
| X25519+ML-KEM-768 | pure-Python (validation only) | 2.215 | 2.857 | 3.865 | 8.937 | 0.186 | 100 |
| BB84-sim | simulation | 0.000 | 0.000 | 0.000 | 0.718 | 0.305 | 100 |
| Hybrid(ML-KEM-768+BB84-sim) | liboqs (headline) | 0.198 | 0.218 | 0.258 | 1.499 | 0.273 | 100 |

Timing: time.perf_counter, 3 warm-ups, population standard deviation. liboqs rows create a new liboqs context per call (as in the team script), so liboqs vs OpenSSL is not a pure library comparison.

Machine: 12th Gen Intel(R) Core(TM) i5-12450H, 8 cores, 15.73 GiB; Windows-11-10.0.26300-SP0; Python 3.14.5; liboqs 0.16.0; cryptography 50.0.2; power plan High performance; run 2026-12-08 15:00:22.

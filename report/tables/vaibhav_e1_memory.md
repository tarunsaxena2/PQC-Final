# E1 memory

| Scheme | Back-end | tracemalloc peak (KiB) | process baseline (MiB) | process peak (MiB) | delta (MiB) | kind |
|---|---|---|---|---|---|---|
| ML-KEM-512 | liboqs (headline) | 7.3 | 48.45 | 48.65 | 0.20 | peak_wset |
| ML-KEM-512 | pure-Python (validation only) | 150.2 | 39.72 | 39.88 | 0.16 | peak_wset |
| ML-KEM-768 | liboqs (headline) | 9.8 | 48.26 | 48.45 | 0.20 | peak_wset |
| ML-KEM-768 | OpenSSL (not headline) | 2.6 | 41.82 | 41.91 | 0.10 | peak_wset |
| ML-KEM-768 | pure-Python (validation only) | 233.4 | 39.57 | 39.91 | 0.34 | peak_wset |
| ML-KEM-1024 | liboqs (headline) | 12.6 | 48.33 | 48.53 | 0.20 | peak_wset |
| ML-KEM-1024 | OpenSSL (not headline) | 3.5 | 41.44 | 41.54 | 0.10 | peak_wset |
| ML-KEM-1024 | pure-Python (validation only) | 337.4 | 39.84 | 40.16 | 0.31 | peak_wset |
| X25519+ML-KEM-768 | liboqs (headline) | 13.4 | 48.49 | 50.52 | 2.04 | peak_wset |
| X25519+ML-KEM-768 | OpenSSL (not headline) | 4.1 | 41.66 | 41.99 | 0.33 | peak_wset |
| X25519+ML-KEM-768 | pure-Python (validation only) | 236.7 | 39.84 | 42.08 | 2.25 | peak_wset |
| BB84-sim | simulation | 59.1 | 39.72 | 40.60 | 0.88 | peak_wset |
| Hybrid(ML-KEM-768+BB84-sim) | liboqs (headline) | 64.0 | 48.21 | 50.01 | 1.80 | peak_wset |

tracemalloc sees only the Python heap; native liboqs memory shows only in the process-level figure. delta = peak_wset after the trials minus the idle baseline of the same fresh process.

Machine: 12th Gen Intel(R) Core(TM) i5-12450H, 8 cores, 15.73 GiB; Windows-11-10.0.26300-SP0; Python 3.14.5; liboqs 0.16.0; cryptography 50.0.2; power plan High performance; run 2026-12-08 15:00:22.

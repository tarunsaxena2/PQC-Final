# E1 sizes and communication overhead

| Scheme | Back-end | public key (B) | ciphertext (B) | wire total (B) | B_PQC (B) | B_QKD classical (B) | wire % of 16 KiB |
|---|---|---|---|---|---|---|---|
| ML-KEM-512 | liboqs (headline) | 800 | 768 | 1568 | 1568 | - | 9.57 |
| ML-KEM-512 | pure-Python (validation only) | 800 | 768 | 1568 | 1568 | - | 9.57 |
| ML-KEM-768 | liboqs (headline) | 1184 | 1088 | 2272 | 2272 | - | 13.87 |
| ML-KEM-768 | OpenSSL (not headline) | 1184 | 1088 | 2272 | 2272 | - | 13.87 |
| ML-KEM-768 | pure-Python (validation only) | 1184 | 1088 | 2272 | 2272 | - | 13.87 |
| ML-KEM-1024 | liboqs (headline) | 1568 | 1568 | 3136 | 3136 | - | 19.14 |
| ML-KEM-1024 | OpenSSL (not headline) | 1568 | 1568 | 3136 | 3136 | - | 19.14 |
| ML-KEM-1024 | pure-Python (validation only) | 1568 | 1568 | 3136 | 3136 | - | 19.14 |
| X25519+ML-KEM-768 | liboqs (headline) | 1216 | 1120 | 2336 | 2336 | - | 14.26 |
| X25519+ML-KEM-768 | OpenSSL (not headline) | 1216 | 1120 | 2336 | 2336 | - | 14.26 |
| X25519+ML-KEM-768 | pure-Python (validation only) | 1216 | 1120 | 2336 | 2336 | - | 14.26 |
| BB84-sim | simulation | 0 | 0 | 648 | 0 | 648.9 | 3.96 |
| Hybrid(ML-KEM-768+BB84-sim) | liboqs (headline) | 1184 | 1088 | 2920 | 2272 | 648.9 | 17.82 |

PQC sends more bytes than the BB84 classical channel; its advantage is no quantum hardware, no distance limit and software deployment.

Machine: 12th Gen Intel(R) Core(TM) i5-12450H, 8 cores, 15.73 GiB; Windows-11-10.0.26300-SP0; Python 3.14.5; liboqs 0.16.0; cryptography 50.0.2; power plan High performance; run 2026-12-08 15:00:22.

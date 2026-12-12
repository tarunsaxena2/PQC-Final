# E4 BB84 QBER sweep

| QBER (%) | time (ms) | sifted bits | leaked bits | classical bytes | sessions | success rate | trials |
|---|---|---|---|---|---|---|---|
| 0.0 | 0.77 | 4101 | 107 | 2191 | 1.00 | 100% | 30 |
| 0.5 | 1.18 | 4083 | 242 | 2207 | 1.00 | 100% | 30 |
| 1.0 | 1.83 | 4093 | 384 | 2447 | 1.10 | 100% | 30 |
| 2.0 | 2.78 | 4101 | 665 | 2411 | 1.07 | 100% | 30 |
| 3.0 | 3.36 | 4112 | 958 | 2297 | 1.00 | 100% | 30 |
| 5.0 | 4.89 | 4098 | 1435 | 2356 | 1.00 | 100% | 30 |
| 7.0 | 6.14 | 4099 | 1941 | 2420 | 1.00 | 100% | 30 |
| 9.0 | 7.44 | 4103 | 2372 | 2474 | 1.00 | 100% | 30 |
| 11.0 | 10.02 | 4104 | 2555 | 6063 | 2.60 | 90% | 30 |
| 13.0 | 2.66 | 4086 | 0 | 13125 | 6.00 | 0% | 30 |

8192 qubits per session, abort above 0.11, up to 6 sessions. This is a software simulation, not quantum security.

Machine: 12th Gen Intel(R) Core(TM) i5-12450H, 8 cores, 15.73 GiB; Windows-11-10.0.26300-SP0; Python 3.14.5; liboqs 0.16.0; cryptography 50.0.2; power plan High performance; run 2026-12-08 09:47:37.

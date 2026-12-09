## Table 3.2 draft: modules (from the repo; fill the Owner column)

| Module | Purpose (first docstring line) | Lines | Owner |
|---|---|---|---|
| code/audio_layer/audio_core.py | Audio layer: QIM on mid-band DCT, dither, keyed permutation, clipping guard. | 176 | |
| code/audio_layer/audio_stub.py | Audio-layer stub (Week 1 Day 2). Stores bytes, no real embedding. | 34 | |
| code/container.py | container.py - FROZEN INTERFACE v1 (real implementation). Owner: Uday, container and integrity layer. | 6 | |
| code/container_crypto.py | container_crypto.py - body encryption + integrity (encrypt-then-MAC). | 121 | |
| code/container_header.py | container_header.py - container v1 header (fixed positions, read first by the receiver). | 85 | |
| code/pqc_stego_benchmark.py | pqc_stego_benchmark.py | 1248 | |

## Table 3.1 draft: environment of THIS machine (use the timing-machine sheet for the report)

| Item | Value |
|---|---|
| Python | 3.14.0 |
| OS | Windows-11-10.0.26300-SP0 |
| CPU | Intel64 Family 6 Model 154 Stepping 3, GenuineIntel |
| Logical cores | 12 |
| RAM (GiB) | 15.6 |
| cryptography | 50.0.2 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| psutil | 7.2.2 |
| openpyxl | 3.1.5 |
| matplotlib | 3.11.2 |
| pytest | 9.2.0 |
| liboqs | not importable here |

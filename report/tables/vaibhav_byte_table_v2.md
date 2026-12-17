# v2 byte table (Week 5, Vaibhav)

All sizes in bytes. Key, ciphertext and signature sizes are fixed by FIPS 203 / FIPS 204. The container v2 fields come from `notes/vaibhav/week5/container_v2_layout.json` (**ASSUMED layout: replace with Uday's final spec**).

## Signature sizes (ML-DSA, FIPS 204)

| Algorithm | verification key | signing key | signature | signature as % of a 20 s clip (51,652 B) |
|---|---|---|---|---|
| ML-DSA-44 | 1312 | 2560 | 2420 | 4.69 |
| ML-DSA-65 | 1952 | 4032 | 3309 | 6.41 |
| ML-DSA-87 | 2592 | 4896 | 4627 | 8.96 |

## Key exchange sizes

| Scheme | public key / ek file | ciphertext | wire total (ek + ct) |
|---|---|---|---|
| ML-KEM-512 | 800 | 768 | 1568 |
| ML-KEM-768 | 1184 | 1088 | 2272 |
| ML-KEM-1024 | 1568 | 1568 | 3136 |
| X25519+ML-KEM-768 | 1216 | 1120 | 2336 |

## Container overhead per message (fixed part, without CBC padding of 1 to 16 bytes)

| Key exchange | v1 (plaintext magic, CBC + HMAC, no signature) | v2 without signature (GCM) | v2 with ML-DSA-44 | v2 with ML-DSA-65 (default) | v2 with ML-DSA-87 |
|---|---|---|---|---|---|
| ML-KEM-512 | 827 (1.6%) | 803 (1.55%) | 3225 (6.24%) | 4114 (7.96%) | 5432 (10.52%) |
| ML-KEM-768 | 1147 (2.22%) | 1123 (2.17%) | 3545 (6.86%) | 4434 (8.58%) | 5752 (11.14%) |
| ML-KEM-1024 | 1627 (3.15%) | 1603 (3.1%) | 4025 (7.79%) | 4914 (9.51%) | 6232 (12.07%) |
| X25519+ML-KEM-768 | 1179 (2.28%) | 1155 (2.24%) | 3577 (6.93%) | 4466 (8.65%) | 5784 (11.2%) |

Percentages are of the 51,652 B capacity of a 20 s clip. Reed-Solomon parity and the sync marker (Yatharth, V8-6) come on top and are not in this table.

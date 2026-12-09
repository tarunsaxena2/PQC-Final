# E1 byte table

| Scheme | Back-end | public key | ciphertext / wire total | B_PQC | B_QKD (classical) | mean total ms |
|---|---|---|---|---|---|---|
| ML-KEM-512 | liboqs | 800 | 1568 | 1568 | - | 0.424 |
| ML-KEM-512 | pure | 800 | 1568 | 1568 | - | 5.656 |
| ML-KEM-768 | liboqs | 1184 | 2272 | 2272 | - | 0.622 |
| ML-KEM-768 | openssl | 1184 | 2272 | 2272 | - | 0.341 |
| ML-KEM-768 | pure | 1184 | 2272 | 2272 | - | 8.770 |
| ML-KEM-1024 | liboqs | 1568 | 3136 | 3136 | - | 0.844 |
| ML-KEM-1024 | openssl | 1568 | 3136 | 3136 | - | 0.471 |
| ML-KEM-1024 | pure | 1568 | 3136 | 3136 | - | 12.539 |
| X25519+ML-KEM-768 | liboqs | 1216 | 2336 | 2336 | - | 0.750 |
| X25519+ML-KEM-768 | openssl | 1216 | 2336 | 2336 | - | 0.499 |
| X25519+ML-KEM-768 | pure | 1216 | 2336 | 2336 | - | 8.937 |
| BB84-sim | simulation | 0 | 648 | 0 | 648.9 | 0.718 |
| Hybrid(ML-KEM-768+BB84-sim) | liboqs | 1184 | 2920 | 2272 | 648.9 | 1.499 |

wire total = public key + ciphertext for ML-KEM rows; classical traffic for BB84-sim;
public key + ciphertext + classical traffic for the hybrid row. Only liboqs rows are headline results.

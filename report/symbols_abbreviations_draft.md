# List of Symbols (new or changed)
| Symbol | Meaning |
|---|---|
| K_AES | AES-128 encryption key, 16 B, from the 64-byte HKDF output |
| K_perm | permutation key, 16 B; sets the keyed embedding order of the body (the symbol is K_perm everywhere) |
| K_MAC | HMAC-SHA256 key, 32 B |
| H | container header: magic, version, level, mode byte, KEM ciphertext, body length |
| T (tag) | authentication tag: HMAC-SHA256, 32 B (AES-GCM option: 16 B) |
| B_PQC, B_QKD | bytes sent on the wire by the PQC key exchange and by the BB84 classical channel (Eq. 6.2) |
| rho | latency share of key exchange, T_kx / T_total |
| step, N | final QIM step size and frame size (take the values from Yatharth's notation sheet) |

# List of Abbreviations (new or changed)
HMAC, MAC (message authentication code), CBC, GCM, X25519, KEM, ML-KEM, HKDF, QIM, DCT, BER, PSNR, QKD, BB84, PQC, "magic" (the 4-byte value PQCS at the start of the header), "mode byte" (header byte selecting the key mode and the cipher).
# Container layer interface v1 (frozen) - owner: Uday

Import everything from `container` (code\container.py).

## Header (fixed positions, read first by the receiver)
| Field | Bytes | Notes |
|---|---|---|
| magic | 4 | PQCS (plaintext; recorded as a detectability limitation) |
| version | 1 | 1 |
| level | 1 | 1 = ML-KEM-512, 2 = ML-KEM-768, 3 = ML-KEM-1024 |
| mode byte | 1 | low 4 bits: 0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim; bit 4 (0x10): AES-GCM; other bits reserved, must be 0 |
| KEM ciphertext | 768 / 1088 / 1568 | length fixed by level |
| body_len | 4 | big endian; BODY BYTES = IV + ciphertext + tag; the header is not counted |

Header length: 779 / 1099 / 1579 bytes.

## Functions
- header_encode(Header) -> bytes; header_decode(bytes) -> Header; header_len(level); peek_header_len(first 7 bytes)
- body_length(n, gcm=False) -> body bytes for an n-byte file
- pack(file_bytes, keys64, header) -> body as a 0/1 uint8 array (8 * body_len bits)
- unpack(body_bits, keys64, header) -> file bytes, or ContainerError
- pack_bytes / unpack_bytes: same, body as bytes (for embed_body / extract_body)
- bits_to_bytes, bytes_to_bits, zeroise(*bytearrays)

## Keys
keys64 = derive_keys output: K_AES [0:16], K_perm [16:32] (not used here), K_MAC [32:64].

## Body
CBC + HMAC (default): IV 16 + ciphertext (PKCS7) + tag 32. The tag covers header + IV + ciphertext.
GCM (option): nonce 12 + ciphertext + tag 16, header as associated data.
Authentication is verified before decryption. Every failure raises ContainerError with one message.

## Overhead (ML-KEM-768)
Header 1099 B; body overhead 49 to 64 B (CBC) or 28 B (GCM); about 2.2% of 51,652 B capacity.

## Open point
hybrid-x25519: where does the sender's X25519 public key (32 B) go? Decision pending.

## Change: hybrid-x25519 header (decided at the Week 3 team vote)
In mode 1 (hybrid-x25519, level 2 only) the kem_ct field is 1120 B: ML-KEM-768 ciphertext (1088) then the
sender's X25519 public key (32). The header is 1131 B in that mode (1099 B in the other modes). The key is
inside the authenticated header, so the MAC and GCM cover it. header_len(level, mode) and ct_len(level, mode)
take the mode; peek_header_len reads the mode from byte 6 of the 7-byte prefix.
Key-layer security parameter 512 / 768 / 1024 maps to level 1 / 2 / 3 via container.LEVEL_OF (convert once, in the facade).
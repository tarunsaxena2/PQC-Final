# Container v2 spec (draft for the Week 5 Day 1 sign-off) - owner: Uday

Status: DRAFT. Items marked DECISION need all four members before the freeze. Container v1 (v7 submission,
tag audio-layer-final) is not changed: v2 is new files (container_v2_*.py), so the v1 tests keep passing.
All integers are big endian. CT(level) = ML-KEM ciphertext bytes: 768 / 1088 / 1568 for level 1 / 2 / 3.

## 1. What changes from v1
| v1 | v2 |
|---|---|
| plaintext magic PQCS at a fixed position | no magic anywhere |
| level, mode byte, body_len in a plaintext header | only level is outside; mode, flags and lengths are inside the encrypted block |
| AES-128-CBC + HMAC (GCM optional) | AES-256-GCM only |
| no sender authentication | optional ML-DSA signature, inside the encrypted block |

## 2. Wire layout (embedded mode)
Two byte strings go into the audio, in this order:
A. KEY BLOB, at positions derived from the receiver's public key (audio layer, DECISION D-2).
B. SEALED BLOCK, at positions derived from K_perm (as in v1).

### A. Key blob (plain form; the wire form is XORed with a mask, section 3). Size KB = CT(level) + 36
| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | CT(level) | kem_ct | ML-KEM ciphertext |
| CT | 32 | slot32 | sender X25519 public key in hybrid-x25519; 32 random bytes in the other modes |
| CT+32 | 4 | sealed_len | size of the sealed block in bytes |
Level 2: kem_ct 0..1087, slot32 1088..1119, sealed_len 1120..1123 (KB = 1124).

### B. Sealed block. Size sealed_len = 38 + sig_len + payload_len
| Offset | Size | Field |
|---|---|---|
| 0 | 12 | nonce (random, fresh per message) |
| 12 | pt_len | AES-256-GCM ciphertext of the plaintext below, pt_len = 10 + sig_len + payload_len |
| 12 + pt_len | 16 | GCM tag |

Plaintext (before encryption):
| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 | version | 2 |
| 1 | 1 | mode | 0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim |
| 2 | 1 | flags | bit 0 = signed; all other bits 0 |
| 3 | 1 | reserved | 0 |
| 4 | 2 | sig_len | 0 when unsigned |
| 6 | sig_len | signature | ML-DSA signature |
| 6 + sig_len | 4 | payload_len | |
| 10 + sig_len | payload_len | payload | the hidden file |

### ct-file mode (--ct-file, DECISION D-1)
The key blob bytes are written to a separate file (same bytes as the wire form) and the audio carries only the
sealed block. Nothing derived from public data is then in the audio.

## 3. Mask and position seed (public-key-derived)
mask = SHAKE-256 of the text "PQCS2-blob-mask" followed by ek, first KB bytes. wire_blob = plain_blob XOR mask.
header_seed = SHAKE-256 of the text "PQCS2-blob-pos" followed by ek, first 16 bytes (given to the audio layer).
ek = the receiver's ML-KEM public key bytes. Both sides know it.
Why: an unmasked length field starts with zero bytes and an X25519 public key always has its top bit clear, which
would be fixed patterns. The mask removes them for anyone who does not know ek. It is NOT a secret:
whoever knows ek and this format can find and parse the blob (use ct-file mode against that adversary).

## 4. What is covered
- GCM key: K_AES (32 B) from derive_keys v2. Nonce: 12 random bytes (os.urandom).
- AAD = text "PQCS2" + level (1 B) + plain key blob (kem_ct + slot32 + sealed_len).
- The tag
Write-Utf8 "notes\week5\container_v2_spec.md" @'
# Container v2 spec (draft for the Week 5 Day 1 sign-off) - owner: Uday

Status: DRAFT. Items marked DECISION need all four members before the freeze. Container v1 (v7 submission,
tag audio-layer-final) is not changed: v2 is new files (container_v2_*.py), so the v1 tests keep passing.
All integers are big endian. CT(level) = ML-KEM ciphertext bytes: 768 / 1088 / 1568 for level 1 / 2 / 3.

## 1. What changes from v1
| v1 | v2 |
|---|---|
| plaintext magic PQCS at a fixed position | no magic anywhere |
| level, mode byte, body_len in a plaintext header | only level is outside; mode, flags and lengths are inside the encrypted block |
| AES-128-CBC + HMAC (GCM optional) | AES-256-GCM only |
| no sender authentication | optional ML-DSA signature, inside the encrypted block |

## 2. Wire layout (embedded mode)
Two byte strings go into the audio, in this order:
A. KEY BLOB, at positions derived from the receiver's public key (audio layer, DECISION D-2).
B. SEALED BLOCK, at positions derived from K_perm (as in v1).

### A. Key blob (plain form; the wire form is XORed with a mask, section 3). Size KB = CT(level) + 36
| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | CT(level) | kem_ct | ML-KEM ciphertext |
| CT | 32 | slot32 | sender X25519 public key in hybrid-x25519; 32 random bytes in the other modes |
| CT+32 | 4 | sealed_len | size of the sealed block in bytes |
Level 2: kem_ct 0..1087, slot32 1088..1119, sealed_len 1120..1123 (KB = 1124).

### B. Sealed block. Size sealed_len = 38 + sig_len + payload_len
| Offset | Size | Field |
|---|---|---|
| 0 | 12 | nonce (random, fresh per message) |
| 12 | pt_len | AES-256-GCM ciphertext of the plaintext below, pt_len = 10 + sig_len + payload_len |
| 12 + pt_len | 16 | GCM tag |

Plaintext (before encryption):
| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 | version | 2 |
| 1 | 1 | mode | 0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim |
| 2 | 1 | flags | bit 0 = signed; all other bits 0 |
| 3 | 1 | reserved | 0 |
| 4 | 2 | sig_len | 0 when unsigned |
| 6 | sig_len | signature | ML-DSA signature |
| 6 + sig_len | 4 | payload_len | |
| 10 + sig_len | payload_len | payload | the hidden file |

### ct-file mode (--ct-file, DECISION D-1)
The key blob bytes are written to a separate file (same bytes as the wire form) and the audio carries only the
sealed block. Nothing derived from public data is then in the audio.

## 3. Mask and position seed (public-key-derived)
mask = SHAKE-256 of the text "PQCS2-blob-mask" followed by ek, first KB bytes. wire_blob = plain_blob XOR mask.
header_seed = SHAKE-256 of the text "PQCS2-blob-pos" followed by ek, first 16 bytes (given to the audio layer).
ek = the receiver's ML-KEM public key bytes. Both sides know it.
Why: an unmasked length field starts with zero bytes and an X25519 public key always has its top bit clear, which
would be fixed patterns. The mask removes them for anyone who does not know ek. It is NOT a secret:
whoever knows ek and this format can find and parse the blob (use ct-file mode against that adversary).

## 4. What is covered
- GCM key: K_AES (32 B) from derive_keys v2. Nonce: 12 random bytes (os.urandom).
- AAD = text "PQCS2" + level (1 B) + plain key blob (kem_ct + slot32 + sealed_len).
- The tag therefore covers kem_ct, the X25519 slot, sealed_len, level, mode, flags, signature and payload.
- Signature message M = text "PQCS2-sig" + level + mode + kem_ct + slot32 + payload_len (4 B)
  + SHA3-256(payload) + SHA3-256(ek of the receiver). The receiver fingerprint stops a signed message being
  re-sent to another receiver. The signature is checked against the pinned sender key (Vaibhav's design).

## 5. Receiver procedure (order matters)
1. Level from the receiver key file. Compute mask and header_seed from ek. Read KB bytes at the key blob positions
   (or read the ct-file) and unmask.
2. Reject if sealed_len < 38 or sealed_len > capacity of the audio (before reading anything else).
3. Candidate modes = those the receiver's key material and flags allow (pqc, hybrid-x25519, hybrid-qkdsim).
   For each candidate: decapsulate / combine, derive K_AES and K_perm (the mode is in the HKDF info),
   read the sealed block at the K_perm positions, GCM-decrypt with the AAD above.
4. No candidate passes the tag: fail with ONE generic message (wrong key, damaged data or not a container).
5. Parse with bounds: version == 2, mode == the candidate, reserved bits zero, 10 + sig_len + payload_len == pt_len.
6. If --verify was given (or flags.signed is set): verify the signature against the pinned sender key.
   Mismatch, or verification requested but not signed: hard fail.
7. Only now release the output file. No partial output on any failure.

## 6. Overhead (before ECC): CT(level) + 74 + sig_len bytes
Level 2: unsigned 1162 B; ML-DSA-44 3582 B; ML-DSA-65 4471 B; ML-DSA-87 5789 B. Full table: scratch\v2_overhead.py.
Reed-Solomon (V8-6) and the low-payload policy (V8-4) come on top of this.

## 7. Keys needed from the key layer (Vaibhav)
K_AES 32 B and K_perm 16 B, derived with separate labels that include the mode. No K_MAC in v2.
The long-term signing key is separate from these.

## 8. Decisions to sign off
| ID | Decision | Recommendation | Who |
|---|---|---|---|
| D-1 | Where the key blob travels | embedded (default) and --ct-file (optional) | Yatharth, Tarun |
| D-2 | Seed for the key blob positions | derived from ek (public); a pre-shared static key adds key management | Yatharth, Vaibhav |
| D-3 | How the receiver learns the mode | trial over allowed candidates; the tag decides | Vaibhav, Tarun |
| D-4 | Signature location | inside the encrypted block, signing a plaintext transcript | Vaibhav, Uday |
| D-5 | Mask on the key blob | yes (public-key-derived) | Yatharth |
| D-6 | v1 or v2 on extract | facade tries v2 first, then v1; or a --format flag | Tarun |
| D-7 | Low-payload fraction | define whether it counts container overhead (see section 6) | Yatharth |
| D-8 | ML-DSA parameter set | Vaibhav chooses; size is paid from payload capacity | Vaibhav |

## 9. Tests (D2 and D3)
- T17: round trip for all three modes, signed and unsigned, both blob transports; payload 0, 1, 15, 16, 17 B and 1 MiB.
- T18: flip every bit of kem_ct, slot32, sealed_len, level, nonce, ciphertext (including the signature region) and
  tag: always rejected. Also wrong key, wrong mode candidate, wrong pinned sender key.
- T19: fuzz random and mutated key blobs and sealed blocks in all three modes: error only, no crash, no hang,
  no huge allocation.

## 10. Limits to state in 6.12c
- The mask and position seed come from public data: no secrecy against an adversary who knows ek and the format.
- ML-KEM ciphertext and X25519 keys are assumed to look random after masking; this is not proven. E11 checks fixed patterns only.
- The sealed block size is visible as the amount of embedded data; the payload length is not padded.
- Trial decryption costs one extra key derivation, sealed-block read and GCM attempt per candidate mode.
- Signature bytes cost 6 to 11 percent of a 20 s clip's capacity (see section 6).
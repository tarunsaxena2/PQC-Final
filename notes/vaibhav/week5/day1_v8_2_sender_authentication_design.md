# V8-2 Sender authentication: design note (Week 5, Day 1)

Owner: Vaibhav Gautam. Status: for the D1 design freeze. Everything below is implemented in
`code/key_layer/sender_auth.py` and tested in `tests/test_v8_sender_auth.py`.

## 1. The problem

ML-KEM gives the receiver a shared secret, but it does not say who the sender is. The receiver's public
key is public, so anyone can build a stego file that decrypts correctly. Today the receiver cannot tell
Alice's file from Mallory's. (The v7 ML-DSA demo covered the other direction: the receiver signs its own
public key `ek`, so the sender knows it has the right `ek`. Week 5 adds the missing half.)

## 2. The fix in one sentence

The sender signs the container with a long-term ML-DSA key. The receiver keeps the sender's verification
key pinned (stored in advance after comparing its fingerprint over a trusted channel) and rejects any file
that is not signed by exactly that key.

## 3. Parameter set

| Set | verification key | signing key | signature | signature as % of a 20 s clip (51,652 B) |
|---|---|---|---|---|
| ML-DSA-44 | 1,312 B | 2,560 B | 2,420 B | 4.69 % |
| **ML-DSA-65 (default)** | 1,952 B | 4,032 B | **3,309 B** | **6.41 %** |
| ML-DSA-87 | 2,592 B | 4,896 B | 4,627 B | 8.96 % |

Sizes are from FIPS 204 and were checked against liboqs (`tests/test_v8_sizes.py`).

Choice: **ML-DSA-65** by default (NIST category 3, the same level as ML-KEM-768). ML-DSA-44 is selectable
with `--alg ML-DSA-44` when payload space matters (it saves 889 bytes per message). The signature is the
biggest single item of overhead, so Yatharth's low-payload policy (V8-4) must count it: 3,309 B + 2 B length
prefix are fixed on every file, whatever the payload size.

## 4. What is signed

```
message = "PQC-STEGO container-signature v2"      domain string (never reused for anything else)
        | alg_id (1 B)                            signature algorithm
        | len(header) (4 B) | header              container header bytes, INCLUDING the mode byte and the KEM ciphertext
        | len(nonce) (1 B)  | nonce               AEAD nonce of the body
        | SHA-256(receiver ek)                    binds the file to one receiver (not transmitted)
```

Why these fields:

* **Header and mode byte**: an attacker cannot change the mode, the level, the cipher flag or the KEM
  ciphertext without breaking the signature.
* **Nonce**: ties the signature to this one encryption.
* **Receiver key hash**: a signed file for Bob cannot be passed off as a file for Carol (the "surprise
  forwarding" attack).
* **Length prefixes**: no two different inputs can produce the same message bytes.
* **Not signed: the encrypted body.** The signature must exist before the AES-GCM tag is computed, because
  the tag also covers the signature (roadmap: "header, mode byte and signature in the authenticated data").
  The body is protected by the GCM tag under a key only the receiver can derive from the signed KEM
  ciphertext, so nobody can swap the body without detection.
* Signing keys are independent of the session secret: they are never derived from `ss`.

## 5. Key files (frozen format)

| File | Content | Secret? |
|---|---|---|
| `sender.sigvk` | `PQSV` . version(1) . alg_id(1) . verification key | no |
| `sender.sigsk.enc` | `PQSK` . version(1) . alg_id(1) . salt(16) . log2(n) . r . p . nonce(12) . AES-256-GCM(signing key); the whole prefix is associated data | yes (scrypt, same as the receiver dk file) |
| `pins.json` | readable JSON: name, algorithm, fingerprint, verification key (base64) | no |

alg_id: 1 = ML-DSA-44, 2 = ML-DSA-65, 3 = ML-DSA-87. The private key lives in a **separate file** from the
public key. Wrong passphrase and damaged file give the same plain error on purpose.

## 6. Fingerprint and pinning

* Fingerprint = first 16 bytes of SHA-256(`"PQSV-fingerprint"` . alg_id . verification key), shown as eight groups of
  four hex digits (`6bef-fdbc-8c9b-784b-8673-02b2-ebaa-9204`). The algorithm is inside the hash.
* `pin-add` stores a key **only if the fingerprint the user types equals the key file's fingerprint**. The
  fingerprint must come over a trusted channel (voice, in person, a signed note), not with the key file.
* Verification uses the **pinned** key. A key that arrives with the stego file is never trusted. A different key
  under a pinned name is a **hard failure**, not a warning. Replacing a pin needs `--replace`.

## 7. Where it plugs in (no other module changes its spec)

| Who | What they call | Spec line |
|---|---|---|
| Uday (container v2) | signature field = `sig_len (2 B)` + signature, placed after the header; **AAD of AES-GCM = header + signature field**; signature length from `sender_auth.signature_size(alg)` | "signature field with a length prefix" |
| Tarun `hide --sign KEYFILE` | `load_signing_key(path, passphrase)` then `sign_container(sk, alg, header, nonce, ek_bytes)` | `--sign` |
| Tarun `extract --verify` | `PinStore(path)` then `verify_pinned(store, name, header, nonce, ek_bytes, signature)` | `--verify`, flags `--pin-store`, `--sender NAME` |
| Yatharth | nothing: the signature travels inside the container bytes he embeds | none |

Receiver order of checks (so unauthenticated data is never trusted): parse header -> decapsulate -> derive keys
-> **verify signature under the pinned key** -> AES-GCM decrypt-and-verify -> release the file only if both pass.

Error messages for the facade spec (all plain, none contains key material):

| Case | Message |
|---|---|
| signature does not verify | `sender signature is not valid` |
| key file is not the pinned key | `sender key does not match the pinned key` |
| name not in the pin store | `no pinned key for this sender name` |
| signature field has the wrong length | `signature field has a wrong length for the pinned algorithm` |
| liboqs without ML-DSA | `liboqs-python is not available: ...` |

## 8. What this does and does not give

Gives: the receiver knows the file was produced by the holder of the pinned signing key; headers cannot be
altered or re-targeted; a swapped key is rejected. ML-DSA is a post-quantum signature, so this holds against a
quantum attacker too.

Does not give: protection if the sender's signing key is stolen (then the thief is Alice); protection if the
receiver pins the wrong fingerprint (the trusted-channel step is part of the design and must be stated in 6.12a);
revocation (a pin is removed by hand); anonymity of the sender (the signature identifies the key holder only to
the receiver, who holds the pin).

## 9. Done when (roadmap)

Authentication design note written (this file); Uday can size the signature field (3,311 B with ML-DSA-65);
Tarun can map it to `--sign` / `--verify` (section 7).

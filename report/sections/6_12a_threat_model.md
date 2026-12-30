# 6.12a Threat model and sender authentication

Owner: Vaibhav Gautam. Figure 6.12a-1: `report/figures/vaibhav_fig_6_12a_v8_sender_auth.png`.
The E1 v2 numbers come from `results/vaibhav/v2/e1_v2_vaibhav-laptop_20261229.json`; `[ref: ...]` markers are
mapped to the reference list by the reference-list owner.

## 6.12a.1 Threat model

Two attackers are considered.

**Passive attacker.** Reads every stego file and may store it for decades (harvest now, decrypt later). The payload is
protected by a secret that comes from ML-KEM-768 (FIPS 203 [ref: FIPS 203]). The default mode, hybrid-x25519, combines that
secret with an X25519 secret through HKDF, so the key stays safe if either half is broken: ML-KEM protects against a future
quantum computer, X25519 against an unforeseen weakness in the young lattice scheme. The attacker also sees the container
header, which is public by design (6.12b); it carries no key.

**Active attacker.** Can also modify files, build files of their own and substitute keys. Against modification, AES-256-GCM
authenticates the header, the mode byte, the signature and the body, so any changed byte is rejected before data is released.
The remaining active attacks are the ones that key exchange alone cannot stop, treated next.

## 6.12a.2 Key exchange is not authentication

ML-KEM gives the receiver a shared secret, but not the identity of the sender. The receiver's public key is public, so anyone
can encapsulate to it and build a file that decrypts correctly. A receiver therefore could not tell a file from Alice from a
file from Mallory. The v7 system had this gap and listed it as a limitation; its ML-DSA demo covered only the opposite
direction (the receiver signs its own public key `ek`, so the sender can detect a substituted `ek`).

## 6.12a.3 What v8 implements

**The sender signs the container with ML-DSA-65** (FIPS 204 [ref: FIPS 204], through liboqs). ML-DSA is a post-quantum signature, so
authentication also holds against a quantum attacker. ML-DSA-44 and ML-DSA-87 are selectable.

| Signed field (container v2) | Why it is signed |
|---|---|
| domain string `PQC-STEGO message-signature v2`, algorithm id and message length (added by the key layer) | the signature cannot be reused for any other purpose, for example the v7 `ek` signature, and cannot be moved to another algorithm |
| tag `PQCS2-sig`, security level and mode | level and mode cannot be changed or downgraded |
| KEM ciphertext and the 32-byte X25519 slot | the key-exchange value cannot be swapped |
| payload length and SHA3-256 of the payload | the signature covers the hidden file itself, not only the headers |
| SHA3-256 of the receiver's public key (not transmitted) | a file made for Bob cannot be passed off as a file for Carol |

The signature is placed **inside the sealed block**: it is encrypted and authenticated together with the payload by AES-256-GCM, so an outsider cannot read it, strip it or replace it without breaking the GCM tag, and the hash of the payload it contains reveals nothing about the payload. The container builds the message and passes it as opaque bytes to the key layer, which signs it (`Signer.sign`) and verifies it (`PinnedVerifier.verify`, which returns a boolean against the pinned key only).

**The receiver pins the sender's verification key.** A key is pinned only after its fingerprint (16 bytes of SHA-256 over the
algorithm id and the key, shown as eight groups of four hexadecimal digits) has been compared over a trusted channel: by voice or
in person. Verification uses the pinned key and never a key that arrives with the file. A different key under a pinned name is a
hard failure. The signing key is stored in its own passphrase-protected file (scrypt and AES-256-GCM, like the receiver's
decapsulation key) and is independent of the session secret.

The receiver works in this order: read the key blob, decapsulate and derive the candidate keys for each possible mode, open the sealed block with AES-256-GCM (a wrong mode, a wrong key or a changed byte fails the tag), verify the signature under the pinned key, and release the file only if both checks pass; on any failure no output file is written. Errors are plain and carry no key material (`sender signature is not valid`, `sender key does not match the pinned key`, `no pinned key for this sender name`); a bad signature, an unpinned name and a wrong pinned key all end with exit code 3.

### Evidence

* Sign and verify round trip passes for ML-DSA-44, -65 and -87; a wrong key, and a change of any byte of the header, the
  nonce, the receiver key hash or the signature, are rejected (`tests/test_v8_sender_auth.py`).
* The demo (`tools/v8_auth_demo.py`) shows the genuine file accepted and eight failure cases rejected: a wrong fingerprint at pinning,
  a flipped header bit, a flipped nonce bit, a file re-targeted to another receiver, a flipped signature bit, a forgery signed with the
  attacker's own key, the attacker's key file offered as the sender's, and an unpinned sender name.
* Cost: signature 3,309 B (6.41 % of the 51,652 B capacity of a 20 s clip) plus a 2 B length prefix; with the assumed v2 layout the
  fixed overhead of ML-KEM-768 with ML-DSA-65 is 4,434 B (8.58 %), against 1,147 B (2.22 %) in v7 (Table 6.12a-1, byte table v2).
  Measured on the timing machine (E1 v2, liboqs 0.16.0, 30 trials after 3 warm-ups, High performance power plan): ML-DSA-65 key generation 0.465 ms, signing 1.89 ms (sd 0.85), verification 0.527 ms (sd 0.011) (Table 6.12a-2). For comparison, one X25519+ML-KEM-768 key exchange takes 0.770 ms (sd 0.026) on the same machine. Sender authentication therefore adds about 1.9 ms to hide and 0.5 ms to extract. The percentages are of total capacity; version 3 allows only 10 % of capacity, counted after error correction, so signed files need a carrier of about 60 s.

| Table 6.12a-1: ML-DSA sizes (FIPS 204) | verification key | signing key | signature | % of 51,652 B |
|---|---|---|---|---|
| ML-DSA-44 | 1,312 B | 2,560 B | 2,420 B | 4.69 |
| ML-DSA-65 (default) | 1,952 B | 4,032 B | 3,309 B | 6.41 |
| ML-DSA-87 | 2,592 B | 4,896 B | 4,627 B | 8.96 |

| Table 6.12a-2: ML-DSA timing (mean, sd; 30 trials; liboqs 0.16.0) | keygen ms | sign ms (sd) | verify ms (sd) |
|---|---|---|---|
| ML-DSA-44 | 0.270 | 1.271 (0.826) | 0.351 (0.009) |
| ML-DSA-65 (default) | 0.465 | 1.888 (0.850) | 0.527 (0.011) |
| ML-DSA-87 | 0.730 | 2.511 (1.414) | 0.829 (0.020) |

Signing time varies more than verification (the standard deviation is about 45 % of the mean for ML-DSA-65): ML-DSA signing repeats an
internal step until a candidate signature is accepted, so some signatures take longer. Verification is stable. Source:
`results/vaibhav/v2/e1_v2_vaibhav-laptop_20261229.json`, run 2026-12-29 13:11:30, Intel Core i5-12450H (8 cores, 12 threads), 15.73 GiB RAM,
Windows 11 (10.0.26300), Python 3.14.5, cryptography 50.0.2, liboqs 0.16.0 (liboqs-python 0.16.0.2); no pre-flight warnings.

## 6.12a.4 Hardened encryption and key use

The encryption key is now AES-256 (32 B) with AES-256-GCM as the default cipher; AES-128 and CBC with HMAC-SHA256 remain as options.
Each key comes from its own HKDF label (encryption, permutation, MAC, and two reserved labels for header positions and a sync marker that the current tool does not use), with the mode, the ML-KEM level and
the key size bound into every label. Every message uses a fresh KEM encapsulation, so each message has its own key and a repeated
GCM nonce cannot occur in practice; 300 packed messages gave 300 different nonces (`tests/test_v8_key_reuse.py`).

## 6.12a.5 Receiver key check (version 3)

Sender authentication protects the receiver. The sender also needs to know that the public key belongs to the intended
receiver, because a substituted key would let an attacker read the message. The receiver signs the public key file with a
long-term ML-DSA-65 identity key. The sender pins the matching verification key after comparing its fingerprint over a
trusted channel, and the command-line tool and GUI verify the signature before any encapsulation. A swapped key, a swapped
signature, a missing signature or an unpinned name stops the operation and writes no file (`tests/test_v9_t22_t24.py`).

The hybrid combiner now also hashes both ciphertexts and both receiver public keys. New key files need a passphrase of at
least 12 characters and use scrypt with N = 2^17. The default back-end is liboqs, with no silent fallback.

## 6.12a.6 Secret stego key (version 3)

Each sender-receiver pair shares a secret 32-byte stego key over a trusted channel. The audio layer derives the header
positions and a synchronisation marker from it, so the receiver's public key is no longer enough to locate the header.
Hide and extract require the key. It is not an encryption key, its file is not passphrase-protected, and it does not make
the hidden data undetectable. Positions depend on the stego key only, so each pair needs its own key.

**Clean-account test (T15, 30 December 2026).** The packaged program (SHA-256 `73ce490a...7ea97477`) was run in a new
Windows user account on the project laptop. The scripted run had 0 failures: the file was recovered identically, and a
wrong, missing or damaged stego key and a wrong passphrase were refused. A manual run also recovered the file with a
valid sender signature. This was not a separate clean machine (`notes/vaibhav/week6/t15_log.txt`).

## 6.12a.7 Replay

A valid signed file that is sent a second time is still accepted. A signed timestamp, a message ID and a list of seen IDs
(F-08) are written as container version 3 (`code/container_v3.py`), but the tool **does not use it yet**.

## 6.12a.8 Remaining limits (stated, not hidden)

* **The trusted-channel step is part of the security.** If the receiver pins a fingerprint that an attacker supplied, the attacker
  is "Alice". Authentication moves the trust to one fingerprint comparison; it does not remove it.
* **The receiver check is a tool rule.** It is enforced by the v2 command line and the Tk GUI, not by the dashboard, the
  benchmark scripts or the legacy v1 container. A receiver key signature has no expiry.
* **Stego key handling.** Anyone who obtains a pair's stego key can locate its headers. There is no rotation or revocation.
* **A stolen signing key is a stolen identity.** There is no revocation: a pin is removed by hand. The signing-key file is
  passphrase-protected, and a weak passphrase weakens it.
* **The signature costs payload space** (6.41 % of a 20 s clip with ML-DSA-65), on top of the header, and Reed-Solomon parity.
* **Authentication does not make the file undetectable.** Detectability of the stego audio is treated in 6.12b.
* **Side channels.** ML-KEM and ML-DSA run in liboqs, which we rely on without re-verifying its constant-time behaviour. The
  pure-Python ML-KEM is not constant-time and is for validation only. Key wiping in Python is best effort; the passphrase string
  stays in memory until garbage collection. No power or cache measurements were made.
* **Simulation.** The simulated-QKD key file used by hybrid-qkdsim is a simulation; the BB84 code is a classical simulation and is
  never called quantum security.
* **Scope of the tests.** Results come from a Windows 11 laptop with Python 3.14.5 and liboqs 0.16.0; embedded devices were not tested.

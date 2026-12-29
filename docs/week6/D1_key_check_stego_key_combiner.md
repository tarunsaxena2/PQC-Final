# Week 6 (v9), D1: receiver key check, stego key, combiner

Owner: Vaibhav Gautam. Covers F-04, F-11, F-14a. Status: needs Yatharth's and Tarun's approval.

## 1. Receiver key check (F-04)
**Problem.** The sender accepted any `.ek`. An attacker who swaps in their own key can read the message.

**Design.**
1. The receiver makes a long-term identity key once: `sign-keygen --name bob` (ML-DSA-65).
2. The receiver signs the public key: `sign-ek --ek receiver.ek --sign bob.sigsk.enc` -> `receiver.ek.sig`.
3. The receiver sends `.ek`, `.ek.sig`, `bob.sigvk`, and tells the fingerprint by phone or in person.
4. The sender pins it: `pin-add --store receiver_pins.json --name bob --vk bob.sigvk --fingerprint ...`
5. `hide --receiver-pins receiver_pins.json --receiver bob` verifies before encapsulating. Failure: exit 4, no file.

Signature file: `"PQRS" | version 1 | algorithm id | signature`. Signed message:
`"PQC-STEGO receiver-key v1" | level (2) | ek length (4) | ek`. The ek of a hybrid pair includes the X25519 key.
It is domain separated from the container signature.

**Limits.** Trust rests on the fingerprint comparison. No expiry or revocation. Enforced by the v2 command line
and the Tk GUI. The facade checks only when asked; benchmarks, the dashboard and `--container v1` do not check.

## 2. Secret stego key (F-11)
- 32 random bytes from the operating system (`stego-keygen --out stego.key`).
- File: `"PQSTEGK1" | key (32) | first 4 bytes of SHA-256` (detects damage, not tampering).
- Shared in person or over an already trusted channel, never with the stego file. It is stored unencrypted.
- Header seed: `HMAC-SHA256(key, "PQC-STEGO header-position v3" | SHA-256(ek))`, first 16 bytes.
- **Open (Yatharth):** `audio_v2.py` must use `position_seed()` instead of `header_seed(ek)`, and the CLI/GUI
  need `--stego-key` (Tarun). Until then F-11 is **not fixed**.

## 3. Hybrid combiner (F-14a)
`ss = HKDF-SHA256(ss_mlkem | ss_x25519, info = "pqc-stego-v3 x25519+mlkem768 combiner" | SHA-256(T))`

T is, each with a 4-byte length: ML-KEM ciphertext, sender's ephemeral X25519 public key, receiver's ML-KEM ek,
receiver's X25519 public key. The receiver takes its own public keys from its secret key.

**Compatibility.** Hybrid files hidden before this change cannot be extracted. Old key files still work.

## 4. Related (F-05, F-13)
New keys need a 12-character passphrase and use scrypt N = 2^17; old key files still open with their passphrase.
`auto` means liboqs only; pure-Python and OpenSSL must be named.

## Approval
| Member | Date | Comment |
|---|---|---|
| Yatharth Raghuvanshi | | |
| Tarun Saxena | 2026-12-29 | Approved. Minor: unpinned receiver error says "sender"; short passphrase gives exit 2 in keygen but 4 in sign-keygen. F-11 still open. |

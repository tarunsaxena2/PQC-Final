# D3 Checks: nonce and key reuse, side-channel note (Week 5)

Owner: Vaibhav Gautam. Evidence: `tests/test_v8_key_reuse.py`, `tests/test_v8_keys_v2.py`, and the rerun of T1 to T4 and T16
(`run_week5_vaibhav.bat tests`, log in `results/vaibhav/v2/`).

## 1. Nonce and key reuse: what was checked

| Risk | Check | Result |
|---|---|---|
| Same KEM output used twice | 25 encapsulations to one `ek` per back-end (ML-KEM-512/768/1024, hybrid-x25519, file level) | no repeated ciphertext, no repeated secret; the X25519 ephemeral public key is new each time |
| Same keys used for two messages | two sessions to one `ek`: all five derived keys compared | every key differs |
| Repeated GCM nonce | 300 `container_crypto.pack` calls with GCM | 300 different nonces |
| One key used for several jobs | five labels (aes, perm, mac, hdr, sync), context bound | all different; none is a slice of another; none is a prefix of the v1 block |
| Signing key tied to the session | `derive_keys_v2` has no signing label; `sign_container` has no `ss` parameter | independent by construction |
| Signature reused in another place | a v7 `ek` signature offered as a container signature | rejected (different domain string) |

Why a repeated nonce is not a practical risk here: every message starts with a fresh KEM encapsulation, so every
message has its own AES key. A (key, nonce) pair could repeat only if the KEM produced the same secret twice. A
random 96-bit nonce under one key is the textbook GCM limit (about 2^32 messages per key for a 2^-32 collision
bound); here one key encrypts one message.

Rule for the code owners: **never cache a KEM encapsulation or reuse `ss` for a second message.** `hide` must call
`encapsulate_to_file_key` once per file.

## 2. Side-channel note (for 6.12a and the limitations note)

What we rely on:

* **Constant-time comparison.** The container compares MAC tags with `hmac.compare_digest`; AES-GCM tag checking
  happens inside the `cryptography` wheel (OpenSSL). The key layer compares only public values (fingerprints), which
  need no constant-time handling.
* **liboqs for the core operations.** ML-KEM and ML-DSA run in liboqs (C). The liboqs project states that its
  implementations are built to avoid secret-dependent branches and memory access; **we did not re-verify this**, we
  rely on the library and name its version (0.16.0).
* **Implicit rejection.** A corrupted ML-KEM ciphertext gives a different secret, not an error that depends on
  the secret (test T3).
* **Randomness.** `os.urandom` (system CSPRNG on Windows) for salts, nonces and the dither; liboqs uses its own
  system RNG for keys and encapsulation.

What Python cannot guarantee (state this plainly):

* The pure-Python ML-KEM back-end is **not constant-time**. It is for validation and development only; no headline
  result uses it.
* Python `bytes` are immutable and may be copied by the interpreter, so `zeroise` is **best effort**. The passphrase
  `str` also stays in memory until garbage collection.
* Python-level branching (length checks, error paths) is not timing-hardened. Those branches depend only on public data
  (lengths and file formats), not on keys.
* Garbage collection, swap files and crash dumps may keep copies of keys. Full memory hygiene needs a compiled language.
* No measurement of power, cache or electromagnetic leakage was done. Results come from Windows laptops, not hardened
  hardware, and embedded devices were not tested.

## 3. Done when

Checks documented (this file); T1 to T4 and T16 pass with liboqs (log saved by `run_week5_vaibhav.bat tests`);
the side-channel note is ready to paste into the report.

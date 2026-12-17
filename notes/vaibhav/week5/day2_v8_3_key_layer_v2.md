# V8-3 Key layer v2 (Week 5, Day 2): what was built and how the others use it

Owner: Vaibhav Gautam. Code: `code/key_layer/keys_v2.py`, `sender_auth.py`, `modes.py`, `keygen_tool.py`,
`key_layer_cli.py`. Tests: `tests/test_v8_keys_v2.py`, `test_v8_sender_auth.py`, `test_v8_key_reuse.py`, `test_v8_sizes.py`.

## 1. Key schedule v2 (`derive_keys_v2`)

```python
from key_layer import derive_keys_v2, derive_for_mode_v2
keys = derive_keys_v2(ss, k_qkd=None, level=768, mode="hybrid-x25519", aes_bits=256)   # -> KeysV2
keys.k_aes   # bytearray, 32 B (AES-256) or 16 B (aes_bits=128)
keys.k_perm  # 16 B  keyed permutation of the body (Yatharth)
keys.k_mac   # 32 B  only for the optional CBC + HMAC cipher (unused with GCM)
keys.k_hdr   # 16 B  seed for keyed header positions (V8-1, Yatharth / Uday)
keys.k_sync  # 16 B  seed for the keyed sync marker (V8-6, Yatharth)
keys.zeroise()                                   # best effort, wipes all five
```

* One HKDF label per key (`pqc-stego-v2/<label>/<context>`), so no key is a slice of another and none is a prefix of
  the v1 block. The context binds the schedule version, ML-KEM level, mode code and AES key size into every key.
* `derive_keys` (v1, 64 B) is **unchanged**, so the v7 container and test T4 still pass. The v2 container uses `KeysV2`.
* `derive_for_mode_v2(mode, ss, qkd_keyfile, level=, aes_bits=)` is the v2 counterpart of `derive_for_mode`.
  hybrid-qkdsim without a readable key file fails with a plain error.
* `KeysV2.block64()` gives the old `K_AES(16) | K_perm(16) | K_MAC(32)` layout, for AES-128 only.
* `repr(keys)` never shows key bytes.

### What Uday must change (his module, not touched here)
`container_crypto._split()` expects a 64-byte block and slices `[0:16]` and `[32:64]`. For AES-256-GCM take
`keys.k_aes` (32 B) directly. K_MAC is not needed with GCM.

### What Yatharth can use
`k_hdr` (header position seed) and `k_sync` (sync marker seed) are ready. They are different from `k_perm` on purpose.
**Open point for V8-1:** the receiver learns `k_hdr` only after decapsulating the KEM ciphertext. A header at keyed
positions therefore needs the ciphertext to arrive another way (`--ct-file`, the separate-ciphertext option) or a
pre-shared stego key. Keyed positions *and* the ciphertext inside the audio cannot both be true. This must be settled
in the D1 spec review with Uday and Yatharth.

## 2. hybrid-x25519 is the default

* `modes.DEFAULT_MODE = "hybrid-x25519"` and `modes.default_mode(level)`: hybrid at ML-KEM-768, `pqc` at 512 and 1024
  (the X25519 hybrid exists for ML-KEM-768 only).
* `generate_receiver_keys(..., hybrid=None)` now follows `default_mode`; `hybrid=False` gives a plain ML-KEM-768 pair.
  Existing callers that pass `hybrid=` explicitly (Tarun's `facade_real.keygen`, default `False`) behave as before.
* `key_layer_cli.py keygen` makes a hybrid pair at 768 by default; `--classical` opts out, `--hybrid-x25519` is kept as an alias.
* **Tarun:** `hide` / `extract` mode defaults and `facade.keygen(hybrid=False)` are yours: change them to `modes.default_mode(level)`.
  Seven v7 tests assumed the old default; they now pass `hybrid=False` (`test_keygen_tool.py`, `test_hybrid_files.py`).

## 3. Sender authentication (`sender_auth.py`)

See `day1_v8_2_sender_authentication_design.md`. API summary:

```python
from key_layer import sender_auth as A
info = A.generate_sender_keys("keys", passphrase, alg="ML-DSA-65", basename="sender")   # .sigvk + .sigsk.enc
alg, sk = A.load_signing_key(info["sk_path"], passphrase)                               # sk is a bytearray: zeroise it
sig = A.sign_container(bytes(sk), alg, header_bytes, nonce, receiver_ek_bytes)          # 3,309 B for ML-DSA-65
store = A.PinStore("pins.json"); store.add("alice", "alice.sigvk", "xxxx-xxxx-...")      # fingerprint typed by the user
A.verify_pinned(store, "alice", header_bytes, nonce, receiver_ek_bytes, sig)             # raises SenderAuthError
```

### Handoff API for Uday and Tarun (added after their request)

`sender_session_keys(ek, mode)` and `receiver_candidate_keys(dk, passphrase, ct, qkd_keyfile)` give K_AES (32 B) and K_perm (16 B)
for each mode; `Signer` and `PinnedVerifier.verify(message, signature) -> bool` do signing and pinned verification.
Full usage in `handoff_uday_tarun.md`.

## 4. CLI added to `key_layer_cli.py`

`sig-keygen`, `sig-fingerprint`, `pin-add`, `pin-list`, `v8-selftest` (see the file header for the exact lines).

## 5. Tests (all pass with liboqs)

| File | What it proves |
|---|---|
| `test_v8_keys_v2.py` | lengths (AES-256 = 32 B, AES-128 = 16 B), determinism, five distinct keys, no key is a slice of another, context binding, QKD input, clean errors, zeroise, default mode and keygen default |
| `test_v8_sender_auth.py` | sign / verify round trip for ML-DSA-44/65/87, wrong key fails, **any changed header / nonce / receiver key / signature byte fails**, garbage never raises, key files and wrong passphrase, fingerprint, pin rules, swapped key is a hard failure, no secret in `pins.json` |
| `test_v8_key_reuse.py` | fresh encapsulation every time (all back-ends, hybrid, file level), new keys for every session, 300 unique GCM nonces, v7 ek-signature cannot be replayed as a container signature |
| `test_v8_sizes.py` | FIPS 204 sizes equal liboqs, container overhead arithmetic |

## 6. Done when (roadmap)

Key layer v2 works end to end; the signature verifies with the right key and fails with a wrong or modified one.

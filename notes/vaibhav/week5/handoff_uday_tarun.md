# Handoff to Uday (container) and Tarun (facade): what the key layer gives you

Code: `code/key_layer/session_v2.py`, `sender_auth.py`, `keys_v2.py`. Tests: `tests/test_v8_handoff_api.py`.
Everything is importable from `key_layer` (`from key_layer import ...`). Replace the stand-ins with these calls.

## 1. K_AES (32 B) and K_perm (16 B) for each mode

Sender (`hide`): one fresh KEM encapsulation, keys for the chosen mode.
```python
from key_layer import sender_session_keys
ct, keys, mode = sender_session_keys("receiver_768.ek", mode=None, qkd_keyfile=None)
k_aes, k_perm = keys.pair()          # 32 B and 16 B, as bytes   (keys.k_aes / keys.k_perm are wipeable bytearrays)
# put `ct` in the container header (1,088 B plain, 1,120 B hybrid-x25519); call keys.zeroise() after use
```
`mode=None` follows the receiver key file (hybrid pair -> `hybrid-x25519`, plain pair -> `pqc`). Ask for
`"hybrid-qkdsim"` explicitly together with `qkd_keyfile="sim.key"`. A mode that does not fit the key file is a plain error.

Receiver (`extract`): the mode is not trusted before the data authenticates, so you get **one KeysV2 per candidate mode**.
```python
from key_layer import receiver_candidate_keys
cands = receiver_candidate_keys("receiver_768.dk.enc", passphrase, ct, qkd_keyfile=None)   # {mode: KeysV2}
for mode, keys in cands.items():
    k_aes, k_perm = keys.pair()
    ...try the AES-GCM tag; the wrong mode fails the tag because the mode is bound into every key
for keys in cands.values(): keys.zeroise()
```

| Key file / ciphertext | Candidate modes returned (in this order) |
|---|---|
| hybrid pair, ct = 1,120 B | `hybrid-x25519` |
| plain pair, ct = 768 / 1,088 / 1,568 B, no QKD key file | `pqc` |
| plain pair, QKD key file given | `pqc`, `hybrid-qkdsim` |

* Without the QKD key file `hybrid-qkdsim` is not a candidate, so extraction fails cleanly (T11). A QKD key file that is
  given but unreadable raises `QkdKeyFileError`.
* A wrong passphrase raises `DkStorageError`; a ciphertext of the wrong length raises `KeyLayerError`. Neither prints key material.
* Other keys on the same object, if you need them: `keys.k_mac` (32 B, CBC + HMAC only), `keys.k_hdr`, `keys.k_sync` (16 B each).
* AES-128 instead of AES-256: pass `aes_bits=128` (then `k_aes` is 16 B).

## 2. verify(message, signature) -> bool against the pinned sender key

Receiver:
```python
from key_layer import PinnedVerifier, container_message
msg = container_message(header_bytes, nonce, receiver_ek_bytes)      # same call on both sides
v = PinnedVerifier("pins.json", "alice")        # raises SenderAuthError("no pinned key ...") if alice was never pinned
ok = v.verify(msg, signature)                    # -> bool, never raises on bad input
v.verify_or_raise(msg, signature)                # same check, raises SenderAuthError with the plain message
```
Sender (`hide --sign`):
```python
from key_layer import Signer, container_message
with Signer.from_file("alice.sigsk.enc", passphrase) as s:           # key is wiped when the block ends
    signature = s.sign(container_message(header_bytes, nonce, receiver_ek_bytes))     # 3,309 B (ML-DSA-65)
```
* The verifier uses only the **pinned** key. A key that arrives with the stego file is never used.
* `message` is any bytes you pass; `container_message` is the recommended one (header incl. mode byte and KEM ciphertext, nonce,
  SHA-256 of the receiver ek, all length-prefixed). The domain string and algorithm id are added inside `sign` / `verify`.
* Signature field in the container = `sig_len` (2 B) + signature; AAD of AES-GCM = header + signature field.
  Signature size comes from `Signer.signature_size` / `PinnedVerifier.signature_size`.
* Order on extract: decapsulate -> `verify` -> AES-GCM decrypt-and-verify -> release the file only if both pass.

## 3. Signing key-file format (Tarun's question): please use this one, drop `sign_keys_v2.py`

| File | What | Created by |
|---|---|---|
| `NAME.sigvk` | public: `PQSV` + version + algorithm id + verification key | `python code\key_layer_cli.py sig-keygen --out keys --name alice` |
| `NAME.sigsk.enc` | private, passphrase-encrypted (scrypt + AES-256-GCM, like the receiver dk file), algorithm id inside | same command |
| `pins.json` | receiver's trusted senders (name, algorithm, fingerprint, key), public data only | `python code\key_layer_cli.py pin-add --store pins.json --name alice --vk alice.sigvk --fingerprint xxxx-...` |

Why keep this one and not a raw `.vk` / `.sk`: the private key is encrypted (a raw `.sk` is a plain secret on disk), the algorithm
id is stored (no wrong-parameter confusion), the fingerprint comparison and pinning are built in, and the key layer owns key
formats (one place to test). Keys you already made in the old format were test data: regenerate with `sig-keygen`.

Facade mapping:

| Flag | Calls |
|---|---|
| `hide --sign alice.sigsk.enc` | passphrase prompt, `Signer.from_file(...)`, `sign(container_message(...))` |
| `extract --verify --pin-store pins.json --sender alice` | `PinnedVerifier(...)`, `verify_or_raise(...)` |

CLI errors (exact messages): `sender signature is not valid`, `sender key does not match the pinned key`,
`no pinned key for this sender name`, `signature field has a wrong length for the pinned algorithm`,
`wrong passphrase or damaged signing key file`.

# Facade on container v2 + key layer v2 (Tarun, Week 5 D2 "real modules")

Use:  `python code\tool_cli_v2.py --container v2 <command> ...`   (default stays `--container v1`)

Sender (Alice):
```
keygen / receiver keys come from the receiver (Bob): keys\receiver_768_hybrid.ek (default at 768; with --plain: receiver_768.ek). `hide` without --mode follows the key file: hybrid key -> hybrid-x25519, plain key -> pqc
python code\tool_cli_v2.py --container v2 sign-keygen --out keys --name alice     (prints a FINGERPRINT; tell Bob over voice / in person)
python code\tool_cli_v2.py --container v2 hide --carrier c.wav --file m.txt --ek keys\receiver_768.ek --out s.wav --ct-file ct.bin --sign keys\alice.sigsk.enc
```
Receiver (Bob):
```
python code\tool_cli_v2.py --container v2 pin-add --store pins.json --name alice --vk alice.sigvk --fingerprint xxxx-xxxx-...   (fingerprint from Alice, not from the file)
python code\tool_cli_v2.py --container v2 extract --stego s.wav --dk keys\receiver_768.dk.enc --ek keys\receiver_768.ek --ct-file ct.bin --verify --pin-store pins.json --sender alice --out got.txt
```

What changed against container v1 (spec `facade_v2_spec.md`, sign-off still needed for these):
- `extract --ek` is REQUIRED (the key blob is masked with a value from the receiver public key). Missing -> exit 5.
- No `.sig` file: the signature is inside the sealed block. `--sig-out` / `--sig-file` are ignored.
- Signing keys are Vaibhav's format: `NAME.sigvk` (public) and `NAME.sigsk.enc` (encrypted). The receiver PINS the sender (`pin-add`, fingerprint
  must match, taken from a trusted channel) and `--verify` uses only the pinned key, never a key that comes with the file.
- `--verify` (no value) + `--pin-store` + `--sender`. Unsigned file, wrong sender, or a name that was never pinned -> exit 3, no output file.
  Wrong fingerprint in `pin-add` -> exit 4 and nothing pinned.
- The mode is inside the encrypted block, so a missing QKD key file shows as exit 4 (authentication), with a hint, not exit 5.
- Payload limit: key blob (1124 B at level 768) + nonce/tag/header (38 B) + signature (3309 B if signed). Signing costs capacity.
- `--ct-file` still does not save capacity: the blob keeps random bytes in the ciphertext slot (fixed blob length in container v2).

Key layer (Vaibhav) is now used directly: `sender_session_keys`, `receiver_candidate_keys` (32 B k_aes, 16 B k_perm per candidate mode),
`Signer`, `PinStore`, `PinnedVerifier`. The temporary SHA-256 key derivation of the first version is gone.

Audio placement: `AudioAdapter` uses `audio_v2`; the key blob is placed at positions derived from `header_seed(ek)` (public-key derived: obfuscation, not secrecy; see limitations_v2 point 15).
Container v1 mode (`--container v1`, default) still uses the old side-file signature and `sign_keys_v2.py`.


## Glue (Uday)
`code/container_v2_glue.py` is now the one place where container v2 meets the key layer. `facade_cv2.hide` calls `glue.seal(...)`; `facade_cv2.extract` calls `glue.receiver_candidates(...)` (not `open_container`, because `--ct-file` must put the real ciphertext into the blob before the keys are derived). Tarun added an optional `backend=` argument to `seal`, `receiver_candidates` and `open_container` so that `--backend` still works; the default behaviour is unchanged. Assumed layout: hybrid-x25519 ct = ML-KEM ct (1,088 B) + X25519 public key (32 B). `ek` = the exact bytes of the receiver `.ek` file, the same on hide and extract.

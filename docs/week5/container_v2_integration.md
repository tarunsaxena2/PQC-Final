# Facade on container v2 (Tarun, Week 5 D2 "swap in real modules")

Use:  `python code\tool_cli_v2.py --container v2 <command> ...`   (default stays `--container v1`)

| Flow | Command |
|---|---|
| hide, signed, ciphertext separate | `hide --carrier c.wav --file m.txt --ek keys\receiver_768.ek --out s.wav --ct-file ct.bin --sign keys\sender_sign.sk` |
| extract and verify | `extract --stego s.wav --dk keys\receiver_768.dk.enc --ek keys\receiver_768.ek --ct-file ct.bin --verify keys\sender_sign.vk --out got.txt` |

Changes against container v1 (spec `facade_v2_spec.md`, sign-off still needed for these):
- `extract --ek` is REQUIRED (key blob is masked with a value from the receiver public key). Missing -> exit 5.
- No `.sig` file: the signature is inside the sealed block. `--sig-out` / `--sig-file` are ignored.
- `--verify` on an unsigned stego, or with a wrong sender key -> exit 3, no output file.
- The mode is inside the encrypted block, so a missing QKD key file shows as exit 4 (authentication), with a hint, not exit 5.
- Payload limit: key blob (1124 B at level 768) + nonce/tag/header (38 B) + signature (about 3309 B if signed). Signing costs capacity.
- `--ct-file` still does not save capacity: the blob keeps random bytes in the ciphertext slot (fixed blob length in container v2).

Stand-ins (marked in `code/facade_cv2.py`, one class each):
- `KeyAdapter` (Vaibhav): now k_aes = SHA-256 of the 64-byte key block (TEMPORARY, unreviewed), k_perm = block bytes 16..32,
  verify = ML-DSA-65 against the .vk file. Replace with the key layer's 32 B k_aes / 16 B k_perm per mode and pinned-key verify.
- `AudioAdapter` (Yatharth): key blob is at the FIXED first positions, not placed by `header_seed(ek)`. That is still a position fingerprint.

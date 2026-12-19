# Audio interface v2 (V8-1 header without magic, V8-4 low-payload policy)

Status: DRAFT written by Tarun on Yatharth's behalf so that facade and container could be tested. Yatharth must read, change or accept it, and Uday must confirm it matches the container v2 layout. `audio_core.py` (tag `audio-layer-final`) is NOT changed; everything new is in `code/audio_layer/audio_v2.py`.

## Choice for V8-1
Keyed positions (option 1), seed `header_seed(ek) = SHA-256("PQCS-v2-header-seed" || ek)[:16]`, where `ek` is the receiver ML-KEM public key bytes (identical on both sides). Reason: the receiver knows `ek` before anything is decapsulated, so this works with and without `--ct-file`. The positions come from the same keyed permutation as the body (`perm_from_key`); the body skips them.
Limit: not secret from someone who knows the receiver public key (see limitations_v2.md, point 15). A stronger seed (`k_hdr` from the KEM shared secret) needs the ciphertext first, that is `--ct-file`; it is a later option.

## Function signatures (int16 mono numpy arrays)
| Function | Purpose |
|---|---|
| `header_seed(ek_bytes) -> bytes(16)` | key-derived seed |
| `validate_clip(clip)` | T21: raises `InputValidationError` for float, stereo, non-int16, shorter than one frame |
| `check_policy(clip, header_len, body_len, fraction=0.5)` | V8-4: raises `LowPayloadPolicyError` (a `PayloadTooLargeError`) above the fraction |
| `embed_all_v2(clip, header, body, k_perm, seed)` | validate, capacity check, policy check, embed header at keyed positions, then body |
| `extract_header_v2(stego, n_bytes, seed)` | read the header |
| `extract_body_v2(stego, k_perm, seed, header_len, body_len)` | read the body |

`facade_cv2.AudioAdapter` calls exactly these. `max_payload_bytes` uses the policy fraction, so the estimate matches what `hide` accepts.

## What is tested
`tests/test_audio_v2.py` (14 tests): round trip, wrong seed finds nothing, old fixed-position reader sees noise, header and body positions never overlap, T20 oversize rejected, policy rejects 60% but accepts 40%, T21 float/stereo/short rejected, E11 script passes. `tests/test_tool_cli_cv2.py`: CLI exit 6 for float/stereo, exit 7 for oversize, no output file left behind.

## Not done (still Yatharth's list)
V8-6 sync marker and Reed-Solomon; the embed-fraction value confirmed by E5/E9 reruns; E5, E7, E9 reruns on v2; E10 (CNN) decision; section 6.12b. E11 script: `python scripts\e11_magic_scan.py --out results\v2\e11_magic.csv`.

# Algorithms 1 and 2 for container v1 (Yatharth) - audio-layer view
Check each line against code/audio_layer/audio_core.py and code/container.py in the frozen repo.

## Algorithm 1: Hide (audio side)
Input: carrier clip x (int16, 44.1 kHz mono), header h (11 B + KEM ciphertext), body b (IV + ciphertext + tag), K_perm (16 B), step D
Output: stego WAV, or an error with no output
1. check_fits(x, |h|, |b|): if |h| + |b| > C then raise PayloadTooLargeError (nothing written)
2. split x into F = floor(n / N) frames; X <- orthonormal DCT-II of each frame
3. header: embed bits of h by QIM at coefficient positions 0 .. 8|h| - 1 (band lo..hi, frame by frame)
4. body: pi <- argsort(AES-128-CTR_{K_perm}(0) as uint64); keep positions >= 8|h|; embed bits of b by QIM at those positions in order
5. y <- inverse DCT; add uniform dither in [-0.5, 0.5]; round to int16
6. if any sample leaves the int16 range then raise ClippingError (no output)
7. write the WAV through a temporary file and rename it on success

## Algorithm 2: Extract (audio side)
Input: stego WAV s, step D, K_perm (after the key layer has decapsulated the KEM ciphertext)
Output: body bytes for unpack (container layer), or an error
1. read the fixed-size header prefix: bits at positions 0 .. 8 * ____ - 1, b = round(c / D) mod 2; decode magic, version, level, mode byte (see header_decode)
2. level gives the KEM ciphertext length; read the full header and body length
3. key layer: decapsulate with dk, derive K_AES, K_perm, K_MAC (HKDF, 64 B)
4. pi <- permutation from K_perm; positions >= 8|h|; read 8 * body_len bits by b = round(c / D) mod 2
5. convert the bit array to bytes and pass to unpack (MAC checked before decryption; clean error on failure)

Notes to verify against the frozen code before use:
- Header prefix length in step 1: ____ bytes (7 fixed bytes: magic 4 + version + level + mode, then ciphertext, then 4-byte body length).
- pack returns a bit array; the audio layer takes bytes. State where the np.packbits / np.unpackbits adapter sits (facade, per Tarun): ____
- If Uday's final pack/unpack differs from this description, edit steps 5 of Algorithm 2.

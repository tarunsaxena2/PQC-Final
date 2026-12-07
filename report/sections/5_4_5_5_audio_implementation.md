# 5.4 and 5.5 (Yatharth) - DRAFT. Re-extract all snippets from the frozen repo in Week 4 Day 1.

## 5.4 Audio layer implementation (Python 3.14, Windows, numpy, scipy)
- Module code/audio_layer/audio_core.py. Interface: embed_header, extract_header, embed_body, extract_body, capacity, check_fits, embed_all, free_body_bytes, max_file_bytes.
- Two phases: the receiver first reads a fixed-size prefix of the header, learns the level, then reads the full header and the body length, then reads the body with K_perm.
- The container as the audio layer sees it: header = magic PQCS, version, level, mode byte, KEM ciphertext, body length (11 B + ciphertext); body = IV + ciphertext + tag. pack returns a bit array; the audio layer takes bytes, so a bit/byte adapter sits in the facade (np.packbits / np.unpackbits).
- Algorithm 1 (hide, audio side): check_fits -> DCT frames -> QIM header at positions 0.. -> QIM body at keyed positions -> dither -> int16 rounding -> clipping guard -> write WAV only when complete.
- Algorithm 2 (extract, audio side): read header prefix -> decode header -> read body with K_perm -> hand bytes to unpack.
- Snippet [permutation, from audio_core.py]: ____ (paste the final perm_from_key)

## 5.5 Dither, clipping guard and error handling
- Dither: uniform +/-0.5 added after the inverse DCT, before rounding. Switchable (dither=True/False); dither seed passed per call, so output does not depend on call order.
- Measured effect of dither on BER and PSNR (Week 2 Day 3 table, E6): ____
- Clipping guard: counts samples that would leave the int16 range after rounding; raises ClippingError and produces no output.
- Capacity check before embedding: PayloadTooLargeError, no partial output, no file written (T10).
- Embedded file written through a temporary file and renamed, so a failed write leaves no stego file.
- Limits: a one-sample trim changes the frame count, so the keyed permutation changes and extraction fails (E7).

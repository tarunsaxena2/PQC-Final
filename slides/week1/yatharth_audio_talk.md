# Audio layer talk (10 min) | Yatharth Raghuvanshi | Week 1 Day 5

## 1. Where the audio layer sits (1 min)
file -> AES + HMAC (Uday) -> bits -> keyed permutation -> QIM on DCT -> dither -> 16-bit WAV.
Two phases: header at fixed positions (read first), body at keyed-permuted positions (needs K_perm).

## 2. DCT (2 min)
- Frames of N = 1024 samples, orthonormal DCT-II (scipy dct, norm="ortho").
- Why DCT: energy compaction; small changes stay inaudible.
- Mid-band only: coefficients 32 to 512 (480 per frame). Low band is audible, high band is fragile to compression.

## 3. QIM (3 min)
- Bit 0 -> even multiple of DELTA, bit 1 -> odd multiple.
- Embed: q = round(coef / DELTA); if parity of q is wrong, move one step toward the original value; coef = q * DELTA.
- Extract: round(coef / DELTA) % 2. Blind: no original clip needed.
- DELTA = 6.0 (provisional until E6). Hypothesis: larger DELTA = more robust, lower PSNR.
- Worked example for a slide: coefficient ____, DELTA 6.0, bit ____, result ____.

## 4. Dither (1.5 min)
- 16-bit rounding after the inverse DCT can disturb embedded values.
- Code adds uniform noise in +/-0.5 before rounding; its comment says this decorrelates the rounding error from the embedding change.
- Measured effect of dither on/off on BER: to be done on 6 clips in Week 2 Day 3 (T9).

## 5. Keyed permutation (1.5 min)
- K_perm (16 B) is the AES-128 key. Keystream of AES-128-CTR on zeros, read as uint64, argsort gives the permutation.
- Same key gives same order (test T7). Wrong key gives scrambled bits, which the MAC rejects.
- The first 32 permuted positions carry a 4-byte length, then the body bits.
- The header is not permuted, so a fixed header can reveal a stego file (limitation, 6.12b).

## 6. Numbers so far (1 min)
- Raw capacity for 20 s: 861 frames x 480 = 413,280 bits = 51,660 B. After the 4 B length field: 51,656 B. Plan says 51,652 B; remaining 4 B: ____ (status: ____).
- Synthetic carrier, in-memory int16, 1 / 4 / 16 KiB: BER ____ / ____ / ____, PSNR ____ / ____ / ____ dB.

## 7. Backup questions
- Does Uday's header_decode need a fixed-size prefix so extract_header knows the length?
- Confirm Vaibhav's derive_keys gives a 16 B K_perm.
- Dither RNG is a module-level seeded generator: output depends on call order (reproducibility).

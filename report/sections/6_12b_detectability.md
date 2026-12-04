# 6.12b Steganographic detectability (Yatharth) - DRAFT
Data: results/week3/yatharth/e9_results.csv, e9_offset_hist.png, e7_summary.csv. Step ____, 6 clips, one trial each, fixed seed.

## What is hidden and where
Header (1,099 B for ML-KEM-768) is embedded at fixed, sequential coefficient positions with no key. Body is embedded at positions chosen by a keyed permutation (K_perm, from the KEM secret). Both use QIM on mid-band DCT coefficients (frame 1024, coefficients 32 to 512).

## Statistical tests (E9)
- Parity of round(coeff/step), cover vs stego at 10, 30, 63% of capacity: Cramer's V ____ to ____ (largest at ____). Reading: ____
- Distance of coeff/step to the nearest integer (lattice offset): share of coefficients in the first bin, cover ____ vs stego ____ at 63%. Reading: ____
- Header region only (first 8,792 coefficients): Cramer's V ____ (offset), first-bin share cover ____ vs stego ____. Reading: ____
- Speech vs music: ____

## The fixed header and its magic value
- The header begins with the plaintext magic PQCS at a fixed position, embedded without a key.
- Reading 4 bytes at that position with the true step returned PQCS on ____ of ____ stego files and on ____ of 6 cover files.
- With the step off by one (step - 1, step + 1) it returned PQCS on ____ and ____ of ____ stego files.
- So an observer who knows the format and the step can confirm a stego file in one read. The step is a public parameter of the format, not a secret. This is a limitation of container v1. (Design alternatives: drop the plaintext magic, or send the KEM ciphertext as a separate file, as the plan notes.)

## What this does and does not show
- Tests used: parity and lattice-offset chi-square only. No machine-learning steganalysis, no audio-specific detector. ____
- One trial per clip and fraction, fixed seed and fixed step. Not a general guarantee of undetectability.
- Dither: ____ (state whether it changes the offset statistic; if not measured, say not measured).

## Robustness context (E7, one line per attack; details in 6.9)
Noise ____ ; trimming ____ ; resampling ____ ; MP3 ____. Trimming breaks extraction even for a few samples because the permutation depends on the frame count.

## Limitations
QIM is fragile to heavy processing. Container v1 is detectable by design through its fixed header. Results are from Windows machines only.

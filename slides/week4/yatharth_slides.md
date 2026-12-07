# Yatharth: audio layer slides (3 to 4)

## Slide A: Audio embedding
- Pipeline: file -> AES + HMAC -> bits -> keyed permutation -> QIM on mid-band DCT -> dither -> 16-bit WAV
- Frame N = ____, coefficients ____ to ____ per frame, step D = ____
- QIM: bit 0 = even multiple of D, bit 1 = odd multiple; extraction is blind
- Two phases: header at fixed positions (read first), body at keyed positions (needs K_perm)
- Figure: fig_4_1_qim.png
Speaker notes: ____

## Slide B: Imperceptibility
- 6 real clips (3 speech, 3 music), 30 trials each, 16 KiB payload
- PSNR ____ to ____ dB, SNR ____ to ____ dB, BER ____ over ____ trials
- Capacity ____ B for a 20 s clip; header + MAC = ____ % of capacity
- Figure: demo_waveforms.png (original, stego, difference)
- Honest note: PSNR and SNR are objective measures; informal listening: ____
Speaker notes: ____

## Slide C: Limitations (robustness)
- Survives white noise up to ____ LSB; breaks at ____
- MP3 128 kbit/s: BER ____; resampling: BER ____; trimming: ____ (frame count changes the permutation)
- QIM at this step targets lossless channels (WAV), not lossy codecs
- Expected failure, reported as measured (E7)
Speaker notes: ____

## Slide D: Detectability (E9)
- Parity and lattice-offset chi-square, cover vs stego at 10, 30, 63 % of capacity: Cramer's V ____ to ____
- Fixed header: magic PQCS read from ____ of ____ stego files at the true step, ____ of 6 cover files
- Container v1 is detectable by design; tests used are statistical only, no learned detector
Speaker notes: ____

## Likely viva questions (prepare answers)
1. Why QIM and not LSB? 2. Why mid-band? 3. What does dither do, and what did you measure? 4. Why does MP3 break it? 5. Why does trimming break it? 6. How did you choose the step? 7. Is it undetectable? (No: say what E9 showed.)

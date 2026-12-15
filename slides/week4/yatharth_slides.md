# Yatharth: audio layer slides

## Slide A: Audio embedding
- Pipeline: file -> AES + HMAC -> bits -> keyed permutation -> QIM on mid-band DCT -> dither -> 16-bit WAV
- Frame N = 1024, coefficients 32 to 512 per frame (480), step D = 6.0
- QIM: bit 0 = even multiple of D, bit 1 = odd multiple; extraction is blind
- Two phases: header at fixed positions (read first), body at keyed positions (needs K_perm)
- Figure: fig_4_1_qim.png
Speaker notes: Each frame of 1024 samples is transformed with the DCT. A bit moves one coefficient to the nearest even or odd multiple of 6. The receiver rounds and reads the parity, so the original clip is not needed.

## Slide B: Imperceptibility
- 6 real clips (3 speech, 3 music), 30 trials each, 16 KiB payload
- PSNR 86.73 to 87.13 dB, SNR 56.77 to 72.37 dB, BER 0 over 180 trials
- Capacity 51,660 B for a 20 s clip; header + MAC = 1,131 B = 2.19 % of capacity (ML-KEM-768)
- Figure: demo_waveforms.png (original, stego, difference)
- Honest note: PSNR and SNR are objective measures; informal listening: Informal listening check by the author (one listener, no blinding): no audible difference heard.
Speaker notes: Embedding changes samples by at most 13 to 62 steps in the demo set (max difference per clip), mean squared error about 2.1 to 2.3. Speech SNR is lower because the clips are quieter.

## Slide C: Limitations (robustness)
- White noise: BER 0.0072 at 1 LSB, 0.146 at 2 LSB, about 0.5 from 8 LSB
- MP3: BER 0.10 (320k), 0.25 (192k), 0.32 (128k); resampling: 0.116 (22.05 kHz), 0.0034 (48 kHz); trimming: 0.46 to 0.50 once alignment is lost (frame count changes the permutation)
- QIM at this step targets lossless channels (WAV), not lossy codecs
- Expected failure, reported as measured (E7)
Speaker notes: A 100-sample trim at the end is harmless (BER 0) because the frame count stays 861. Trimming from the start or removing a second breaks the permutation.

## Slide D: Detectability (E9)
- Parity and lattice-offset chi-square, cover vs stego at 10, 30, 63 %: parity V 0.003 to 0.136; offset V up to 0.444 at 63 %
- Fixed header: magic PQCS read from 18 of 18 stego rows at the true step (6 of 6 clips), 0 of 6 cover files; still readable with step off by one on 4 of 6 clips
- Container v1 is detectable by design; tests used are statistical only, no learned detector
Speaker notes: The lattice-offset statistic separates stego from cover when the step is known. The plaintext magic makes detection a one-read check.

## Likely viva questions: see report/checks/yatharth_viva_answers.md

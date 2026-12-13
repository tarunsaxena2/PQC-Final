# 6.12b Steganographic detectability (Yatharth)
Data: e9_results.csv, e9_offset_hist.png, e7_summary.csv. Step 6.0, 6 clips, one trial per clip and fraction, fixed seed.

## What is hidden and where
The header (1,099 B for ML-KEM-768) is embedded at fixed, sequential coefficient positions with no key. The body is embedded at positions chosen by a keyed permutation (K_perm). Both use QIM on mid-band DCT coefficients (frame 1024, coefficients 32 to 512).

## Statistical tests (E9), cover vs stego at 10, 30 and 63 % of capacity
- Parity of round(coeff/step): Cramer's V 0.0031 to 0.1356, largest for speech3 at 63 %. Music clips stay at or below 0.0102; speech clips reach 0.0177 to 0.1356.
- Distance of coeff/step to the nearest integer (lattice offset): share of coefficients in the first bin at 63 %: cover 0.1025 to 0.2264, stego 0.3752 to 0.4066. At 10 % payload stego is above cover on 5 of 6 clips (speech3: 0.2188 vs 0.2264, not above). Offset Cramer's V rises with payload, from 0.0385 to 0.0783 at 10 % to 0.3126 to 0.4444 at 63 %.
- Header region only (first 8,792 coefficients): Cramer's V 0.3198 to 0.6455, independent of payload fraction.
- Speech vs music: parity V is larger for speech.
- Reading: the lattice-offset statistic separates cover from stego clearly at 63 % and weakly at 10 %. The test assumes the attacker knows the step.

## The fixed header and its magic value
- The header begins with the plaintext magic PQCS at a fixed position, embedded without a key.
- Reading 4 bytes at that position with the true step returned PQCS on 6 of 6 stego clips at every payload fraction (18 of 18 rows) and on 0 of 6 cover clips.
- With the step off by one (step - 1 or step + 1) it still returned PQCS on 4 of 6 clips (music1, music3, speech1, speech2) and not on music2 and speech3.
- So an observer who knows the format and the step can confirm a stego file with one read, and a wrong step by one still works on most clips here. The step is a format parameter, not a secret. This is a limitation of container v1. Design alternatives: drop the plaintext magic, or send the KEM ciphertext as a separate file.

## What this does and does not show
- Tests used: parity and lattice-offset chi-square, plus a direct magic read. No machine-learning steganalysis and no audio-specific detector.
- One trial per clip and fraction, fixed seed and step. This is not a general detectability claim.
- Dither: its effect on the offset statistic was not measured.

## Robustness context (E7; details in 6.9)
Noise: BER 0.0072 at 1 LSB and 0.146 at 2 LSB. Trimming: BER 0.46 to 0.50 when frame alignment is lost. Resampling: 0.0034 at 48 kHz, 0.116 at 22.05 kHz. MP3: 0.10 to 0.32.

## Limitations
QIM is fragile to heavy processing. Container v1 is detectable by design through its fixed header. Results come from Windows machines only.

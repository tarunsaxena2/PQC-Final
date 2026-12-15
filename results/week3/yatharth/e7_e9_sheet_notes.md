# E7 and E9 results (Yatharth) - Week 3 Day 3
Machine and versions: versions.txt | Step: 6.0 | Clips: 6 real | Python 3.14.10 | Data: e7_summary.csv, e9_results.csv

## E7: attacks with BER = 0 on all 6 clips
- none: BER 0 on 6 of 6.
- trim_end_100_samples: BER 0 on 6 of 6.

## E7: other attacks (mean BER, min to max, clips with BER 0)
| Attack | BER mean | min..max | BER 0 clips |
|---|---|---|---|
| noise 0.5 LSB (18 runs) | 2.0e-05 | 0 .. 5e-05 | 4 of 18 |
| noise 1 LSB | 0.0072 | 0.00695 .. 0.00747 | 0 of 18 |
| noise 2 LSB | 0.1456 | 0.1445 .. 0.1468 | 0 of 18 |
| noise 4 LSB | 0.4300 | 0.4278 .. 0.4324 | 0 of 18 |
| noise 8 / 16 LSB | 0.4997 / 0.5004 | about 0.498 .. 0.502 | 0 of 18 |
| trim start 1 sample | 0.4593 | 0.4032 .. 0.4999 | 0 of 6 |
| trim start 1024 samples | 0.5003 | 0.4990 .. 0.5022 | 0 of 6 |
| trim end 1 s | 0.4694 | 0.4690 .. 0.4698 | 0 of 6 |
| trim 1 s then pad to original length | 0.0239 | 0.0239 .. 0.0240 | 0 of 6 |
| resample 22.05 kHz and back | 0.1162 | 0.0217 .. 0.4577 | 0 of 6 |
| resample 48 kHz and back | 0.00344 | 0 .. 0.02065 | 5 of 6 |
| MP3 320 kbit/s | 0.1006 | 2e-05 .. 0.4589 | 0 of 6 |
| MP3 192 kbit/s | 0.2497 | 0.0752 .. 0.4768 | 0 of 6 |
| MP3 128 kbit/s | 0.3229 | 0.1098 .. 0.4780 | 0 of 6 |
The "aligned" rows are identical to the unaligned rows for resampling and MP3 in every case.

## E9 (e9_results.csv)
- Parity Cramer's V range: 0.00314 (music2, 10 %) to 0.13562 (speech3, 63 %). Music clips stay at or below 0.0102; speech clips reach 0.0177 to 0.1356.
- Lattice-offset first-bin share at 63 % payload, cover vs stego: 0.1066 vs 0.3765 (music1), 0.1025 vs 0.3752 (music2), 0.1130 vs 0.3762 (music3), 0.1363 vs 0.3843 (speech1), 0.1380 vs 0.3838 (speech2), 0.2264 vs 0.4066 (speech3). Offset Cramer's V at 63 %: 0.313 to 0.444.
- Header-region Cramer's V: 0.3198 (speech2) to 0.6455 (music2).
- Magic PQCS read at the true step: stego 6 of 6 clips at each of the 3 payload fractions (18 of 18 rows), cover 0 of 6.
- With the step off by one (step-1 and step+1): magic still read on 4 of 6 clips (music1, music3, speech1, speech2); not read on music2 and speech3.

## Not done / not measured
- No learned (machine-learning) detector. No listening test. Band and frame sweep: not provided.

# 6.9 Robustness (E7) (Yatharth)
Data: e7_summary.csv, e7_raw.csv. Step 6.0, 6 clips, one embed per clip (noise attacks: 3 seeds per clip, 18 runs), header 1,099 B + 16 KiB body.

| Attack | BER mean | BER min..max | Runs with BER 0 |
|---|---|---|---|
| none | 0.0 | 0 .. 0 | 6 of 6 |
| white noise 0.5 LSB | 2.0e-05 | 0 .. 5e-05 | 4 of 18 |
| white noise 1 LSB | 0.0072 | 0.00695 .. 0.00747 | 0 of 18 |
| white noise 2 LSB | 0.1456 | 0.1445 .. 0.1468 | 0 of 18 |
| white noise 4 LSB | 0.4300 | 0.4278 .. 0.4324 | 0 of 18 |
| white noise 8 / 16 LSB | 0.4997 / 0.5004 | 0.498 .. 0.502 | 0 of 18 |
| trim start 1 sample | 0.4593 | 0.4032 .. 0.4999 | 0 of 6 |
| trim start 1024 samples | 0.5003 | 0.4990 .. 0.5022 | 0 of 6 |
| trim end 100 samples | 0.0 | 0 .. 0 | 6 of 6 |
| trim end 1 s | 0.4694 | 0.4690 .. 0.4698 | 0 of 6 |
| trim end 1 s, then pad to original length | 0.0239 | 0.0239 .. 0.0240 | 0 of 6 |
| resample 22.05 kHz and back | 0.1162 | 0.0217 .. 0.4577 | 0 of 6 |
| resample 48 kHz and back | 0.00344 | 0 .. 0.02065 | 5 of 6 |
| MP3 320 kbit/s | 0.1006 | 2e-05 .. 0.4589 | 0 of 6 |
| MP3 192 kbit/s | 0.2497 | 0.0752 .. 0.4768 | 0 of 6 |
| MP3 128 kbit/s | 0.3229 | 0.1098 .. 0.4780 | 0 of 6 |

- Noise: extraction is error-free without attack; at 0.5 LSB the mean BER is 2.0e-05 (4 of 18 runs error-free); at 1 LSB it is 0.0072; at 2 LSB 0.146; from 4 LSB the BER approaches 0.5 (random). No noise level above 0 was error-free on all runs.
- Trimming: removing samples from the start gives BER 0.46 to 0.50. Removing 100 samples from the end gives BER 0 (the frame count F is unchanged for these clips); removing 1 s changes F and gives 0.469. This is consistent with the keyed permutation depending on F. Padding the removed 1 s back with zeros restores most bits (BER 0.0239, consistent with about 5 % of frames being lost); it does not restore all of them.
- Resampling: 48 kHz and back is error-free on 5 of 6 clips (max 0.0207); 22.05 kHz and back gives a mean BER of 0.116 and up to 0.458.
- MP3: no clip was error-free at 128, 192 or 320 kbit/s (mean BER 0.323, 0.250, 0.101). At 320 kbit/s one clip reached BER 2e-05 and another 0.459.
- Alignment: the "aligned" rows give identical BER to the unaligned rows for every resampling and MP3 case.
- Interpretation: QIM at this step is fragile. It suits lossless channels (WAV); it does not survive lossy coding, 22.05 kHz resampling or loss of frame alignment. Expected, reported as measured.
- Not tested: other codecs, filtering, amplitude scaling, time stretching, deliberate removal attacks.

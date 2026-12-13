# E5 result: imperceptibility (Yatharth)
Setup: 6 real clips (3 speech, 3 music), step 6.0, 30 trials each (180 total), random 1,099 B header + 16 KiB body, random K_perm and dither seed per trial, dither on, Python 3.14.10, machine in versions.txt.
Data: e5_raw.csv (180 rows), e5_summary.csv

| Clip | SNR mean (dB) | PSNR mean (dB) | PSNR sd | BER max | Trials with errors | Guard hits |
|---|---|---|---|---|---|---|
| speech1 | 58.896 | 86.974 | 0.009 | 0.0 | 0 | 0 |
| speech2 | 62.143 | 86.960 | 0.009 | 0.0 | 0 | 0 |
| speech3 | 56.770 | 86.732 | 0.010 | 0.0 | 0 | 0 |
| music1 | 63.638 | 87.109 | 0.011 | 0.0 | 0 | 0 |
| music2 | 72.373 | 87.131 | 0.011 | 0.0 | 0 | 0 |
| music3 | 71.488 | 87.066 | 0.010 | 0.0 | 0 | 0 |

## Observations
- Overall BER: 0 in all 180 trials.
- PSNR across clips: 86.73 to 87.13 dB. Speech 86.73 to 86.97 dB, music 87.07 to 87.13 dB.
- SNR across clips: 56.77 to 72.37 dB (speech 56.77 to 62.14, music 63.64 to 72.37). SNR varies more than PSNR because it depends on signal level.
- Spread across trials: sd 0.009 to 0.011 dB in both PSNR and SNR.
- Clips with guard hits: none.

## Limits
- PSNR and SNR are objective measures. No listening test or perceptual metric (PESQ, ODG) was run. Informal listening check by the author (one listener, no blinding): no audible difference heard.
- The audio is the same in every trial; only payload, key and dither seed vary.
- One payload size (16 KiB) was tested.

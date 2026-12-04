# E5 result: imperceptibility (Yatharth)
Setup: 6 real clips (3 speech, 3 music), step ____, 30 trials each, random 1099 B header + 16 KiB body, random K_perm and dither seed per trial, dither on, Python 3.14.x, machine in versions.txt.
Data: e5_raw.csv (180 rows), e5_summary.csv

| Clip | SNR mean (dB) | PSNR mean (dB) | BER max | Trials with errors | Guard hits |
|---|---|---|---|---|---|
| speech1 | ____ | ____ | ____ | ____ | ____ |
| speech2 | | | | | |
| speech3 | | | | | |
| music1 | | | | | |
| music2 | | | | | |
| music3 | | | | | |

## Observations (only what the table shows)
- Overall BER: ____
- PSNR range across clips: ____ to ____ dB; speech vs music: ____
- Spread across trials (sd): ____
- Clips with guard hits: ____

## Limits
- PSNR and SNR are objective; no listening test or perceptual metric (PESQ, ODG) was run: ____ (state if you did a listening check).
- Same audio each trial; only payload, key and dither seed vary.
- Fixed payload size 16 KiB; other sizes were not tested here.

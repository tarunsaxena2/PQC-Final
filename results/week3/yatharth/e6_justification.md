# E6 result: final QIM parameters (Yatharth)
Machine: see versions.txt | Clips: 6 real (3 speech, 3 music) | Payload: 1,099 B header + 16 KiB body | Test K_perm fixed | Python 3.14.x

## Data
- e6_step_sweep.csv, e6_step_summary.csv, e6_step_sweep.png, e6_band_sweep.csv

## Selection rule
Smallest step with BER = 0 on all 6 clips (clean and with 2 LSB white noise), no clipping-guard hit. Criterion proposed by the audio-layer owner; open to change.

## Result
| Parameter | Provisional (Week 1) | Final | Reason |
|---|---|---|---|
| step (DELTA) | 6.0 | ____ | ____ |
| frame N | 1024 | ____ | ____ |
| band lo..hi | 32..512 | ____ | ____ |
| dither | on | ____ | ____ |

## Observations
- Smallest step with clean BER = 0 on all clips: ____
- Smallest step with noisy BER = 0 on all clips: ____
- PSNR at the chosen step (min / mean over clips, dither on): ____ / ____ dB
- Effect of dither on BER: ____ | on PSNR: ____
- Clips that triggered the clipping guard, and at which step: ____
- Capacity at the chosen band/frame (20 s): ____ B; header + MAC overhead as % of capacity: ____
- Speech vs music difference: ____

## Limits
- Noise probe is white Gaussian noise, 2 LSB, one seed; it is not a robustness claim (E7 covers noise, trimming, resampling, MP3).
- Fixed test key and one 16 KiB payload; BER = 0 here does not prove BER = 0 for every payload and key.
- Embedding is blind QIM; MP3 and resampling are expected to break it (E7).

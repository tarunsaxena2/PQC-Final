# E6 result: final QIM parameters (Yatharth)
Machine: see versions.txt | Clips: 6 real (3 speech, 3 music), 20 s | Payload: 1,099 B header + 16 KiB body | Fixed test K_perm | Python 3.14.10
Data: e6_step_sweep.csv, e6_step_summary.csv, e6_step_sweep.png (e6_band_sweep.csv only if the band sweep was run)

## Selection rule (written in advance)
Smallest step with BER = 0 on all 6 clips, preferably also under 2 LSB white noise, and no clipping-guard hit.

## What the sweep showed (e6_step_summary.csv)
| step | dither | max BER (clean) | max BER (2 LSB noise) | mean PSNR (dB) |
|---|---|---|---|---|
| 4 | on | 7.15e-06 (about 1 bit) | 0.3258 | 90.15 |
| 4 | off | 0.0 | 0.3211 | 90.51 |
| 5 | on | 0.0 | 0.2228 | 88.44 |
| 6 | on | 0.0 | 0.1441 | 86.99 |
| 8 | on | 0.0 | 0.0520 | 84.61 |
| 16 | on | 0.0 | 1.00e-04 | 78.66 |

## Result
| Parameter | Provisional (Week 1) | Final | Reason |
|---|---|---|---|
| step (DELTA) | 6.0 | 6.0 | Working value used in E5, E7, E9 and the demo. By the written rule the smallest clean BER = 0 step with dither on is 5 (4 with dither off). 6.0 is one step above that; BER under 2 LSB noise is 0.144 at 6 against 0.223 at 5. DECISION TO CONFIRM: this deviates from "smallest step". |
| frame N | 1024 | 1024 | Unchanged. No band or frame sweep result was provided, so no alternative was evaluated. |
| band lo..hi | 32..512 | 32..512 | Unchanged, same reason (480 coefficients per frame). |
| dither | on | on (default) | See observations: dither did not reduce BER in this test. |

## Observations (from the files above)
- Smallest step with clean BER = 0 on all 6 clips: 5 (dither on), 4 (dither off).
- Smallest step with BER = 0 under 2 LSB noise on all clips: none in the sweep (best is step 16 with max 1.0e-04).
- PSNR at the chosen step 6, dither on: min 86.72 dB, mean 86.99 dB.
- Effect of dither: at step 6 BER is 0 with and without dither; mean PSNR is 86.99 dB (on) vs 87.17 dB (off), so dither costs about 0.18 dB. At step 2 BER is 1.4e-02 with dither and 7.1e-04 without. In this test dither did not improve BER.
- Clips that triggered the clipping guard: none, at any step from 2 to 16 (clips_guard = 0 in every row). Closest to full scale: music2 (peak 32149, -0.17 dBFS) and music3 (peak 30855, -0.52 dBFS).
- Capacity at N = 1024, band 32..512 (20 s): 51,660 B. Header (ML-KEM-768) 1,099 B = 2.13 % of capacity; header + 32 B MAC = 1,131 B = 2.19 %.
- Speech vs music: PSNR differs little at step 6 (see e5_note.md); SNR differs because speech clips are quieter.

## Limits
- The noise probe is white Gaussian noise (2 LSB, one seed); it is not a robustness claim (E7 covers noise, trimming, resampling, MP3).
- Fixed test key and one 16 KiB payload; BER = 0 here does not prove BER = 0 for every payload and key.
- Embedding is blind QIM; MP3 and resampling break it (E7).

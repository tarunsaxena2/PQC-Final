# Week 2 Day 3: WAV round trip and dither (Yatharth)
Source data: wav_dither.csv (step 6.0, 6 clips, header 1,120 B + body 16 KiB, fixed test K_perm).

| Clip | Peak | BER dither on | PSNR on (dB) | BER dither off | PSNR off (dB) | Status |
|---|---|---|---|---|---|---|
| speech1 | 10819 | 0.0 | 86.96 | 0.0 | 87.13 | ok |
| speech2 | 19061 | 0.0 | 86.94 | 0.0 | 87.12 | ok |
| speech3 | 8069 | 0.0 | 86.71 | 0.0 | 86.87 | ok |
| music1 | 17283 | 0.0 | 87.10 | 0.0 | 87.28 | ok |
| music2 | 32149 | 0.0 | 87.12 | 0.0 | 87.30 | ok |
| music3 | 30855 | 0.0 | 87.05 | 0.0 | 87.22 | ok |

## Findings
- BER after the 16-bit WAV round trip: 0 on all 12 runs.
- Effect of dither on BER: none at step 6.0 (0 with and without).
- Effect of dither on PSNR: dither lowers PSNR by 0.16 to 0.18 dB.
- Clips that triggered the clipping guard: none.

## Software
- Python 3.14.10 | Windows-11-10.0.26300-SP0
- numpy 2.5.5
- scipy 1.18.1
- cryptography 51.0.0
- matplotlib 3.11.2
- psutil 7.2.2
- pytest 9.2.0
- ffmpeg version 9.1-full_build-www.gyan.dev Copyright (c) 2000-2026 the FFmpeg developers

## Code constants (audio_core.py)
- FRAME N = 1024, band = 32..512 (480 coefficients/frame), default DELTA = 6.0
- capacity of a 20 s clip = 51660 B

## E5 (e5_summary.csv)
- step 6.0, trials per clip 30, clips 6
| clip | trials_ok | SNR_mean | PSNR_mean | BER_max | trials_with_errors |
|---|---|---|---|---|---|
| music1 | 30 | 63.638 | 87.109 | 0.0 | 0 |
| music2 | 30 | 72.373 | 87.131 | 0.0 | 0 |
| music3 | 30 | 71.488 | 87.066 | 0.0 | 0 |
| speech1 | 30 | 58.896 | 86.974 | 0.0 | 0 |
| speech2 | 30 | 62.143 | 86.96 | 0.0 | 0 |
| speech3 | 30 | 56.77 | 86.732 | 0.0 | 0 |

## Clips (clip_info.csv)
| file | type | seconds | peak_dBFS | clipped | source | licence |
|---|---|---|---|---|---|---|
| music1.wav | music | 20.0 | -5.56 | 0 |  |  |
| music2.wav | music | 20.0 | -0.17 | 0 |  |  |
| music3.wav | music | 20.0 | -0.52 | 0 |  |  |
| speech1.wav | speech | 20.0 | -9.63 | 0 |  |  |
| speech2.wav | speech | 20.0 | -4.71 | 0 |  |  |
| speech3.wav | speech | 20.0 | -12.17 | 0 |  |  |
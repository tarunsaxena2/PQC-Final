# Table 4.2 (Yatharth) - audio-layer experiments, machine and software
| Item | Value | Source file |
|---|---|---|
| Operating system | Microsoft Windows 11 Pro, 10.0.26300 | versions.txt |
| CPU / RAM | Intel Core i5-13500H (13th Gen) / 16,786,567,168 B (15.6 GiB) | versions.txt |
| Python | 3.14.10 | versions.txt |
| numpy / scipy / cryptography / matplotlib / psutil | 2.5.5 / 1.18.1 / 51.0.0 / 3.11.2 / 7.2.2 | versions.txt |
| ffmpeg | 9.1 (gyan.dev full build, libmp3lame enabled) | ffmpeg check |
| Clips | 6 (3 speech, 3 music), 20 s, 44.1 kHz mono 16-bit, 882,000 samples each; peaks -12.17 to -0.17 dBFS; no clipped samples | clip_info.csv |
| Clip sources and licences | [TODO: not recorded in sources.csv; fill from each clip's source page] | sources.csv |
| Frame N / band / step / dither | 1024 / 32 to 512 / 6.0 / on | e6_justification.md |
| E5 | 6 clips x 30 trials = 180 | e5_summary.csv |
| E6 | 9 steps (2 to 16) x dither on/off x 6 clips = 108 runs | e6_step_summary.csv |
| E7 | one embed per clip; noise attacks 3 seeds per clip | e7_summary.csv |
| E9 | 6 clips x 3 payload fractions (10, 30, 63 %), one trial each | e9_results.csv |
| Timing machine for E1, E2, E4 | not this machine; see the key-layer and tool-layer sheets | - |
Note: this is the author's own machine. The plan lists final Windows machines separately.

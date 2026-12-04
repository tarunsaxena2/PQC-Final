# 6.9 Robustness (E7) (Yatharth) - DRAFT
Data: e7_summary.csv, e7_raw.csv. Step ____, 6 clips, one embed per clip.

| Attack | BER mean | BER min..max | Clips with BER 0 |
|---|---|---|---|
| none | ____ | ____ | ____ |
| white noise 0.5 / 1 / 2 / 4 / 8 / 16 LSB | ____ | ____ | ____ |
| trim start (1 sample, 1024 samples) | ____ | ____ | ____ |
| trim end (100 samples, 1 s) | ____ | ____ | ____ |
| trim 1 s then pad to original length | ____ | ____ | ____ |
| resample 22.05 kHz and back / 48 kHz and back | ____ | ____ | ____ |
| MP3 320 / 192 / 128 kbit/s | ____ | ____ | ____ |

- Noise: extraction survives up to ____ LSB; breaks at ____.
- Trimming: the frame count F changes, so the keyed permutation changes. Trim-then-pad recovers the data: ____.
- Resampling and MP3: ____ (aligned vs unaligned: ____).
- QIM at this step is fragile; it targets lossless channels (WAV). Expected, reported as a limitation.
- Not tested: other codecs, filtering, amplitude scaling, time stretching.

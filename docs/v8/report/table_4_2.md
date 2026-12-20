> **DRAFT - DO NOT SUBMIT: numbers come from the reference layer, not the ported real layer. Rerun Day 4 on the real layer and rebuild.**

# Table 4.2 (v2)

| Item | Value |
|---|---|
| Machine | Windows-11-10.0.26300-SP0 | Intel64 Family 6 Model 186 Stepping 2, GenuineIntel | RAM 15.6 GiB |
| Python | 3.14.10 |
| numpy / scipy | 2.5.5 / 1.18.1 |
| reedsolo | 1.7.0 |
| cryptography | 51.0.0 |
| liboqs-python | not installed |
| Audio layer | reference audio layer (audio_v2_ref.py), NOT the ported real layer |
| Clips | 5 (real clips): music1, music3, speech1, speech2, speech3 |
| QIM step | 40 |
| Frame size N | 512 samples |
| Band (DCT bins) | 40 to 103 (64 bits per frame) |
| Dither | none in the reference layer - FILL FROM THE REAL LAYER |
| Reed-Solomon | nsym=16 (corrects 8 bad bytes per 255-byte block) |
| Sync marker / header | 64 bits / 8 bytes (masked, keyed positions) |
| Payload limit (V8-4) | 30% of capacity |
| E5 trials | 30 per clip, 150 total |
| E7 attempts | 140 across 14 attack settings |
| E9 files | 20 (cover + stego at 10 / 30 / 63%) |
| E11 files | 20 |

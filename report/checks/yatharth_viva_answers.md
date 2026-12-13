# Viva answers, audio layer (Yatharth). Say only what the results show.

1. Why QIM and not LSB? QIM moves a DCT coefficient to a lattice point of the bit's parity and extracts blindly (no original needed). [TODO: cite Chen and Wornell with the page you read]
2. Why mid-band (coefficients 32 to 512)? Low band is more audible, high band is more fragile. Evidence from this project: E6 kept the band unchanged; no band sweep result is available. [TODO: add the source page]
3. What does dither do? It adds uniform noise of +/-0.5 before int16 rounding. Measured: at step 6 BER is 0 with and without it; PSNR is about 0.17 dB lower with dither (86.99 vs 87.17 mean). At step 2 BER was higher with dither (1.4e-02 vs 7.1e-04). We saw no BER benefit.
4. How did you choose the step? Rule: smallest step with BER 0 on all 6 clips. That is step 5 with dither on (4 off). We kept 6.0 as a working value for margin (BER under 2 LSB noise 0.144 vs 0.223); this deviates from the rule and we say so.
5. Imperceptibility? PSNR 86.73 to 87.13 dB, SNR 56.77 to 72.37 dB, BER 0 over 180 trials. Objective measures only; informal listening: Informal listening check by the author (one listener, no blinding): no audible difference heard.. No formal listening test.
6. Why does MP3 break it? Lossy coding changes DCT coefficients by more than half a step. Measured mean BER 0.32 at 128 kbit/s, 0.25 at 192, 0.10 at 320.
7. Why does trimming break it? The frame count changes, so the keyed permutation changes. Measured BER 0.46 to 0.50 for start trims and a 1 s end trim; a 100-sample end trim gave BER 0 because the frame count stayed 861.
8. Is it undetectable? No. The header starts with the plaintext magic PQCS at fixed positions: read from 6 of 6 stego clips at each fraction and 0 of 6 cover clips, and still readable with the step off by one on 4 of 6. Parity Cramer's V 0.003 to 0.136; lattice-offset V up to 0.444 at 63 %. No learned detector was tested.
9. Why does PQC send more bytes than BB84? 2,272 B (public key 1,184 + ciphertext 1,088) against about 739 B (plan figures). The benefit is no quantum hardware, no distance limit, software deployment.
10. Capacity and overhead? 51,660 B for a 20 s clip; ML-KEM-768 header 1,099 B plus 32 B MAC = 1,131 B = 2.19 %.
11. Limits of testing? Windows and Python 3.14 only, one payload size (16 KiB), fixed seeds, 6 clips, no embedded devices, no listening test.
12. Next? Learned steganalysis, robust embedding (error correction), a header without plaintext magic, a perceptual test.
13. Why is sigma = 0 in eq420_recompute? The script re-synthesised integer samples from unchanged coefficients, so rounding returned them exactly. It is not a noise measurement and is not used.

# Viva answers, audio layer (Yatharth). Say only what your results show.

1. Why QIM and not LSB? QIM embeds by moving a DCT coefficient to a lattice point of the bit's parity and extracts blindly. Reason from your sources: ____ (cite Chen and Wornell, page ____).
2. Why mid-band (coefficients ____ to ____)? Low band is more audible, high band is more fragile. Evidence: E6, ____.
3. What does dither do? It adds uniform noise of +/-0.5 before int16 rounding. Measured effect on BER and PSNR: ____ (Week 2 Day 3 table, E6).
4. How did you choose the step? Smallest step with BER 0 on all 6 clips, clean and with 2 LSB noise: ____ (e6_justification.md).
5. Imperceptibility? PSNR ____ to ____ dB, SNR ____ to ____ dB, BER ____. Objective measures only; informal listening: ____. No formal listening test.
6. Why does MP3 break it? Lossy coding changes DCT coefficients by more than half a step. Measured BER at 128 kbit/s: ____.
7. Why does trimming break it? The frame count changes, so the keyed permutation changes. Measured: ____.
8. Is it undetectable? No. The header starts with the plaintext magic PQCS at fixed positions: read from ____ of ____ stego files and ____ of 6 cover files. Statistical tests (parity, lattice offset) gave Cramer's V ____. No learned detector was tested.
9. Why does PQC send more bytes than BB84? 2,272 B (public key 1,184 + ciphertext 1,088) vs about 739 B. The benefit is no quantum hardware, no distance limit, software deployment.
10. What is the capacity and the overhead? ____ B for a 20 s clip; header 1,099 B + 32 B MAC = ____ %.
11. What are the limits of your testing? Windows and Python 3.14 only, one payload size (16 KiB), fixed seeds, 6 clips, no embedded devices.
12. What would you do next? Learned steganalysis, robust embedding (error correction or spread spectrum), header without plaintext magic, a perceptual test.

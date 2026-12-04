# 2.7 Research gap (Yatharth) - REWRITE for the final contributions [Y9]
Replace the old text. It must match Chapter 1 contributions (Vaibhav) and Chapter 7.

Draft (edit to the final facts; every claim below must be true of the final system):
Existing audio-steganography work typically evaluates ____ [sources]. Key exchange for such systems is usually ____ [sources]. QKD needs dedicated hardware and has distance limits (see the QKD note, Section 2.1). The gap addressed here:
1. Key exchange: ML-KEM (NIST FIPS 203), a software-deployable alternative to QKD, with a hybrid mode (X25519 + ML-KEM) and a simulated-QKD hybrid mode, benchmarked with liboqs. [numbers: ____ from final_results.xlsx]
2. Integrity layer: encrypt-then-MAC (AES-128-CBC + HMAC-SHA256, optional AES-GCM) over header, IV and ciphertext, with clean failure on tampering or wrong key. [numbers: ____ from E8]
3. Steganalysis: a statistical test of QIM stego (parity and lattice-offset chi-square) and a test of the fixed header's plaintext magic. [numbers: ____ from E9]
4. Evaluation on real clips: 6 clips (3 speech, 3 music), 30 trials, SNR, PSNR, BER, with robustness failures reported (E7). [numbers: ____ from E5, E7]

Limits to state: Windows and Python 3.14 only; pure-Python ML-KEM is not constant-time; QIM breaks under MP3, resampling and trimming; container v1 is detectable by design through its fixed header; key zeroising is best effort.

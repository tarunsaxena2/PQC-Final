# Chapter 7 Conclusion and future work

## 7.1 Conclusion

The project built a software-only key exchange for audio steganography. A receiver's ML-KEM key pair gives a shared secret; HKDF turns it into a 64 B key block (K_AES, K_perm, K_MAC); the file is encrypted with AES-128-CBC and authenticated with HMAC-SHA256, then hidden in a 16-bit WAV with a keyed permutation and QIM on DCT mid-band coefficients. Three modes are available: pqc, hybrid-x25519 and hybrid-qkdsim (the last reads a simulated key file and is a simulation, not quantum security).

What the measurements show (liboqs 0.16.0, one Windows 11 laptop, Python 3.14.5; source: final_results.xlsx):
- ML-KEM-768 key exchange takes 0.622 ms (100 trials); the pure-Python back-end takes 8.770 ms, about 14 times longer, so it is used only for validation.
- A full hide-and-extract run takes 129 to 150 ms for 1 to 32 KiB payloads. Key exchange is 0.49 to 0.56% of that time for PQC-768 (latency share rho), so the pipeline time is dominated by the audio layer.
- Extraction is lossless in all 20 E2 cells (BER 0).
- PQC puts more bytes on the wire than the BB84 classical channel: 2,272 B for ML-KEM-768 against 648.9 B for the simulation (2,048 qubits, 2% QBER), about 3.5 times. Its advantage is that it needs no quantum hardware, has no distance limit and deploys as software.
- Container v1 adds 1,163 B for a 1 KiB payload (header 1,099 B, IV, padding and a 32 B tag), 2.25% of a 20 s clip's capacity (51,660 B) (E8).

## 7.2 Limitations

- All timing results come from one Windows laptop; no Linux, no other Windows machine and no embedded device was tested.
- The embedding fails under MP3 compression, resampling and trimming (E7). QIM at this step size is meant for lossless channels.
- The container header has a fixed plaintext magic value, so a stego file can be recognised (E9, 6.12b). Only statistical tests were used; no learned detector was tried.
- Key exchange alone does not authenticate the receiver. Signing the public key (ML-DSA, FIPS 204) is shown as a demonstration only.
- The pure-Python ML-KEM is not constant-time, and wiping keys from memory is best effort in Python.
- The BB84 part is a classical simulation. Its byte count depends on the number of qubits and the QBER.
- liboqs rows create a new liboqs context per call, so liboqs against OpenSSL is not a pure library comparison.

## 7.3 Future work

- Test on a second Windows machine, on Linux and on an embedded device; repeat E1 and E2 there.
- Hide the header: send the ciphertext as a separate file, or embed it at keyed positions.
- Make embedding robust to lossy codecs with error-correcting codes or a different transform.
- Train a learned steganalysis detector (CNN) on a public audio dataset.
- Add a QKD-provider interface so a real QKD device could replace the simulator.
- Add signed public keys as part of the tool and run the authentication check by default.

## 7.4 Items removed because they are done (T7)

The old Sections 7.2 and 7.3 are not in the repository. Compare this table with them and delete every matching item from both lists:

| Item | Done by | Evidence |
|---|---|---|
| Integrity (MAC) for the ciphertext | container layer | HMAC-SHA256, tests T5, T6 |
| Evaluation on real audio clips | audio layer | E5, 6 clips, results\week3\yatharth |
| Robustness measurements | audio layer | E7 |
| Statistical steganalysis | audio layer | E9 |
| AES-GCM option | container layer | --gcm flag, E8 |
| X25519 + ML-KEM hybrid | key layer | hybrid-x25519 mode |
| ML-DSA authentication demo | key layer | tools\mldsa_demo.py |
| liboqs back-end and back-end selector | key layer | --backend flag, T2 |
| Process-level memory (psutil) and baseline | tool layer | E1, E2 columns |
| GUI with Keygen, Hide, Extract, Benchmark tabs | tool layer | Section 5.7, T12 |

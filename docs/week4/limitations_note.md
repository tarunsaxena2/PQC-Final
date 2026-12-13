# Limitations note (goes into the package, Week 4 Day 5)

1. Key exchange alone gives no authentication of the receiver. An attacker who swaps the public key is not detected unless the key is signed (ML-DSA demo) or checked another way.
2. QIM embedding is fragile: MP3 compression, resampling, trimming and heavy processing destroy the hidden data (E7). The tool targets lossless channels such as WAV.
3. The container header has a fixed plaintext magic value, so a stego file can be recognised as one (E9, 6.12b). Container v1 is detectable by design.
4. The pure-Python ML-KEM is not constant-time. Headline numbers come from liboqs only.
5. Zeroising keys and buffers is best effort in Python; memory is not guaranteed to be wiped.
6. The simulated-QKD key file (hybrid-qkdsim) and the BB84 code are a classical simulation shared out of band. They do not give quantum security.
7. B_QKD depends on the number of qubits and the QBER: 648.9 B is for 2,048 qubits at 2% QBER (E1); the E4 sweep uses 8,192 qubits per session.
8. All results come from one Windows 11 laptop with Python 3.14.5; no Linux and no embedded device were tested.
9. liboqs rows create a new liboqs context per call, so liboqs against OpenSSL is not a pure library comparison.
10. PQC sends more bytes than the BB84 classical channel (2,272 B against 648.9 B). Its benefit is no quantum hardware, no distance limit and software deployment.

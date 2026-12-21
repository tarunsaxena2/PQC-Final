# 1 Introduction

## 1.1 Background

Most key exchange in use today rests on the difficulty of factoring (RSA) or of discrete logarithms (Diffie-Hellman and elliptic curves). Shor's algorithm solves both problems in polynomial time on a large quantum computer [3]. The resources such an attack needs have been estimated downwards: about 20 million noisy qubits to factor a 2048-bit RSA integer in 2021 [4], and fewer than one million in 2025 [5]. Because encrypted traffic can be recorded today and decrypted later, the risk starts before such a machine exists [6]. NIST has standardised a post-quantum key-encapsulation mechanism, ML-KEM (FIPS 203) [1], and a post-quantum signature, ML-DSA (FIPS 204) [17], and has published its plan for moving away from quantum-vulnerable algorithms [7].

Quantum key distribution (QKD) is the other answer to the same threat. The BB84 protocol [8] lets two parties agree on a secret key whose secrecy rests on quantum physics, but real systems need dedicated optical hardware and links, are limited in distance and key rate, need an authenticated classical channel, and have been attacked through flaws in their devices [9], [12], [13]. These practical limits are summarised in Section 2.1 and in Table 2.1.

## 1.2 Problem statement

A QKD link cannot simply be installed as software on the machines of two ordinary users. A post-quantum KEM can. The question of this project is: **can a standardised post-quantum key exchange (ML-KEM) replace QKD in a practical application, with no quantum hardware, and what does it cost in bytes, time and security properties compared with a BB84 simulation?** The application chosen is hiding an encrypted file inside an ordinary 16-bit WAV audio file, because it needs a shared secret between a sender and a receiver, runs on a laptop, and makes the cost of the key exchange visible next to the cost of the rest of the pipeline.

## 1.3 Why audio steganography

Encryption hides what a message says; steganography also hides that a message exists. Audio is a common carrier that is easy to share and large enough to hold a useful payload. The key exchange supplies the shared secret from which the encryption key and the key that scatters the hidden bits over the audio are both derived (Section 4.3), so the two parts of the system are tied to one key exchange.

## 1.4 Objectives

1. Implement ML-KEM-512, ML-KEM-768 and ML-KEM-1024 key exchange on the liboqs library [14], with a pure-Python and an OpenSSL back-end for validation, and state the back-end behind every result.
2. Offer three key-exchange modes: plain ML-KEM (`pqc`), X25519 combined with ML-KEM-768 (`hybrid-x25519`, the default at ML-KEM-768) and ML-KEM combined with a simulated QKD key (`hybrid-qkdsim`).
3. Derive all keys with HKDF so that each purpose (encryption, permutation, integrity, and two reserved purposes: header position and sync marker) has its own key.
4. Authenticate the sender with an ML-DSA signature and a pinned verification key, because a key exchange alone does not say who the sender is.
5. Build a BB84 software simulation (sifting, error estimation, reconciliation, verification, privacy amplification, retries) as the comparison point, and never call it quantum security.
6. Measure key-exchange time, memory, bytes on the wire and the share of the end-to-end pipeline for ML-KEM and for the BB84 simulation, and report the comparison honestly, including where ML-KEM is worse.
7. Package everything as a Windows tool with a command line, a graphical interface and a clean-install test.

## 1.5 Scope and limits

The project covers software key exchange, key derivation, sender authentication and the key layer of a steganographic tool; the container and audio layers are described in Chapters 3 to 5 by their owners. Results come from Windows machines with Python 3.14; Linux and embedded devices were not tested. BB84 is simulated in software, so no claim about quantum security is made. The steganography is not claimed to be undetectable or robust to compression: both limits are stated in Section 6.12 and the limitations note.

## 1.6 Contributions

* A key layer with three back-ends behind one interface, tests that compare them (cross-decapsulation, FIPS 203 sizes, implicit rejection), and a selector that labels any result that did not come from liboqs.
* Three key-exchange modes with a mode-bound key schedule (HKDF, one label per key, AES-256 by default).
* Sender authentication with ML-DSA and key pinning, with the measured cost in bytes and milliseconds (Section 6.12a).
* A BB84 simulation with an intercept-resend eavesdropper and a QBER sweep (Sections 4.2, 5.6 and 6.7).
* A measured, honest comparison: ML-KEM sends more bytes than the BB84 classical channel, and its advantage is that it needs no quantum hardware, has no distance limit and is deployed as software.
* A test suite and a clean-install procedure (Section 6.1).

## 1.7 Method in brief

The work was done in layers owned by four team members (key, container, audio, tool) against interfaces that were frozen in the first week, with stubs so that each layer could be tested alone. Correctness tests had to pass before any benchmark was run; timing experiments ran in booked, quiet windows on a Windows laptop; every number in the report comes from the final results workbook and is listed in a claims register.

## 1.8 Organisation of the report

Chapter 2 reviews the background: post-quantum cryptography, QKD, hybrid key exchange, steganography and the research gap. Chapter 3 gives the workflow, the development approach, the data flow and the architecture. Chapter 4 gives the design: ML-KEM, the BB84 model, key derivation, the cipher, the audio method and the test data. Chapter 5 describes the implementation. Chapter 6 reports tests, experiments, the security analysis and the discussion. Chapter 7 concludes and lists future work.

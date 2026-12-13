# 3.1 Overall workflow

> Section titles of 3.1, 3.2, 3.6, 3.7 are proposed from the section map. Confirm them against the college format and the old report.

The tool hides a file in a 16-bit mono WAV carrier in six steps. (1) The receiver creates an ML-KEM key pair; the public key (ek) is shared in advance and the private key (dk) is stored passphrase-encrypted (scrypt). (2) The sender encapsulates to ek and obtains a ciphertext and a shared secret. (3) HKDF expands the secret into 64 B: K_AES (16 B), K_perm (16 B) and K_MAC (32 B). (4) The file is encrypted with AES-128-CBC and authenticated with HMAC-SHA256 (encrypt-then-MAC); AES-GCM is an option. (5) The header is embedded at fixed positions and the body at positions chosen by a keyed permutation, using QIM with dither on mid-band DCT coefficients. (6) The receiver reads the header, decapsulates, derives the same keys, verifies the MAC, then decrypts.

Three modes select how the secret is made: pqc (default), hybrid-x25519 (X25519 and ML-KEM-768) and hybrid-qkdsim (ML-KEM and a simulated BB84 key read from a key file shared out of band; a simulation, not quantum security). A 1-byte mode field in the header tells the receiver which mode to use.

Figure 3.1 (workflow diagram) is redrawn in Week 4 Day 1 from tools/make_diagrams.py.

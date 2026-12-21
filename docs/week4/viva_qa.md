# Viva and mock-presentation questions (Tarun's part), with answers from the results

| Question | Short answer (source) |
|---|---|
| Why is key exchange only a small share of the latency? | ML-KEM-768 takes 0.622 ms with liboqs. The whole pipeline takes 129 to 150 ms, almost all of it embedding (81 to 93 ms) and extraction (47 to 56 ms). rho = 0.49 to 0.56% for PQC-768 (E1, E2) |
| Why does PQC send more bytes than BB84? | ML-KEM-768 sends a 1,184 B public key and a 1,088 B ciphertext (2,272 B). BB84-sim's classical channel is 648.9 B (2,048 qubits, 2% QBER). About 3.5 times. The benefit is no quantum hardware, no distance limit, software deployment |
| What is B_QKD? Why not 2,191 B? | Classical-channel bytes of one BB84-sim session: basis announcement, sample comparison, reconciliation, verification tag, retries. 648.9 B is for 2,048 qubits at 2% QBER (E1). E4 uses 8,192 qubits per session, so about four times more |
| Is your BB84 real QKD? | No. It is a classical simulation. We never call it quantum security |
| Why liboqs and not pure-Python? | liboqs is the headline: 0.622 ms against 8.770 ms for pure-Python (about 14 times). Pure-Python is for validation and is not constant-time |
| What does the hybrid mode add? | hybrid-x25519 combines X25519 and ML-KEM-768 so a break of one does not break the key. hybrid-qkdsim reads a simulated key file |
| What does the container cost? | 1,163 B for a 1 KiB payload (header 1,099 B, IV, padding, 32 B tag) = 2.25% of a 20 s clip's capacity (51,660 B) (E8) |
| Why check the MAC before decrypting? | Encrypt-then-MAC: a tampered file is rejected before any decryption, with no partial output |
| What fails and why? | MP3, resampling and trimming destroy the hidden data (E7). QIM is meant for lossless channels |
| Is a stego file detectable? | Container v1: yes, the fixed `PQCS` magic can be found. Container v2: no magic and the key blob sits at keyed positions (E11 scan finds nothing); statistical tests (E9) were used, no learned detector |
| Does the key exchange authenticate the sender? | Container v2: yes, the message carries an ML-DSA-65 signature inside the encrypted block; the receiver pins the sender's fingerprint (`pin-add`) and `--verify` checks it. A wrong sender exits with code 3. The receiver must get the fingerprint over a trusted channel |
| Where was it measured? | One Windows 11 laptop, Python 3.14.5, liboqs 0.16.0, High performance power plan (state what Vaibhav confirms) |
| What did you personally build? | Facade, CLI, GUI, benchmark harness, Excel/JSON export, workflow and architecture figures, report chapters 3, 5, 6.2 to 6.5, 6.11, 6.12d, 7 (say only what is true for you) |
| What if an attacker knows the passphrase? | It only unlocks the `.dk.enc` key file (scrypt). He also needs that file and the stego file; with all three he can read the message, so protect the key file. He cannot sign as the sender (`docs/week5/sir_qa.md`) |
| Why ML-KEM and not RSA? | RSA and ECC fall to Shor's algorithm on a quantum computer; ML-KEM (Module-LWE) has no known quantum attack. AES-256 stays safe against Grover (about 128-bit). DES (56-bit) is broken and not used |
| What does the header leak and how is it protected? | v1 header shows that a stego exists (magic) and its level and mode; the KEM ciphertext is public by design. v2 has no magic, masks the key blob and places it by key; this is obfuscation, not secrecy, if the receiver public key is known (`docs/week5/limitations_v2.md`) |
| Can the file survive some noise? | With `--ecc` (Reed-Solomon, container v2) a few wrong bytes per block are corrected; light noise of one level is recovered in tests. Trimming, resampling and MP3 are still not survived |

# Sir's questions: answers and where the code shows them (Week 5)

Short answers first, then the proof in the repo. State limits plainly; do not say "unbreakable".

| # | Question | Short answer | Where to show it |
|---|---|---|---|
| 1 | Security of ML-KEM, RSA, AES, DES | **ML-KEM-768** (FIPS 203) rests on the Module-LWE lattice problem; no quantum algorithm is known against it. **RSA** (and ECC) fall to Shor's algorithm on a large quantum computer. **AES-256** only loses half its bits to Grover (about 128-bit quantum security), so it stays safe; AES-128 is weaker. **DES** has a 56-bit key and is brute-forced; it is not used here | `docs/week4/viva_qa.md`, dashboard Overview "Security notes" |
| 2 | Attacker knows the passphrase | The passphrase only unlocks the receiver's `.dk.enc` file (scrypt + AES-GCM). With the passphrase **alone** nothing opens: the attacker also needs the `.dk.enc` file **and** the stego file. With both, he can read the message, so the key file must be kept secret. He still cannot sign as the sender (separate signing key with its own passphrase) | `code/key_layer/dk_storage.py`, wrong passphrase exits with code 4 |
| 3 | What is in the header | v1: magic `PQCS`, level, mode, cipher flag, lengths and the KEM ciphertext, in the clear, at the first fixed positions. v2: no magic; key blob (ciphertext, X25519 part, length) masked with a mask from the receiver public key; the mode sits inside the encrypted block | `notes/week5/container_v2_spec.md`, `code/container_v2.py` |
| 4 | Header leak | In v1 the magic shows that a stego file exists and tells level and mode. The KEM ciphertext is public by design and gives no key. The message and keys do not leak. v2 removes the magic and hides the mode | `scripts/e11_magic_scan.py` (v1 magic found, v2 not found) |
| 5 | Where liboqs is used | ML-KEM key pairs, encapsulation and decapsulation, and ML-DSA-65 signatures use liboqs. OpenSSL and pure-Python are fallbacks, labelled "NOT the liboqs result"; headline timings use liboqs only | dashboard Overview (back-ends card), `python code\tool_cli_v2.py backends` |
| 6 | How the header is secured | (a) no magic value; (b) key blob masked; (c) placed at positions from `header_seed(ek)`, so a blind scan finds no pattern; (d) the whole payload sits in AES-256-GCM, so any change fails authentication; (e) optional Reed-Solomon (`--ecc`) repairs a few flipped bytes. **Limit:** the positions come from the receiver *public* key, so this is obfuscation against a blind scan, not secrecy against someone who knows that key | `docs/week5/limitations_v2.md` points 15 and 16, `code/audio_layer/audio_v2.py`, `code/audio_layer/ecc_rs.py` |

## What to say, in order
1. The message is protected by encryption, not by hiding. Hiding only makes it harder to notice.
2. Public-key part: ML-KEM (post-quantum). Data part: AES-256-GCM. Sender identity: ML-DSA-65.
3. The passphrase protects the key file on disk; it is not the message key.
4. v2 removes the fixed magic and hides mode and header position from a blind scan. We say it is not secret from someone who knows the receiver public key.
5. Not claimed: security against MP3, resampling or trimming (the hidden data does not survive them), real quantum security of the BB84 simulation, a listening test.

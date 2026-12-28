# Security assessment: can the project be broken? Is real ML-KEM used?

Checked 25-26 Dec 2026 on commit `999ec6a`. Scripts: `scripts/security_audit/` (run from the repository root; each prints its result).
The runs below were made on a Linux check machine with liboqs 0.16.0 (liboqs-python wrapper 0.17.0). Run them again on the project laptop before quoting them as results of that machine.
This is our own review and test, not an independent audit.

## 1. Is the real liboqs ML-KEM used? Yes (`check_liboqs.py`)
| Check | Result |
|:--|:--|
| liboqs enabled mechanisms | ML-KEM-512/768/1024 and ML-DSA-44/65/87 |
| Sizes reported by liboqs | match FIPS 203 (768: pk 1,184, sk 2,400, ct 1,088, ss 32) and ML-DSA-65 (pk 1,952, sk 4,032, sig 3,309); `details['version'] = FIPS203` |
| Calls counted inside a real hide + extract (the `oqs` classes were wrapped to count) | per run: 1 x keygen, 1 x encaps, 1 x decaps of the chosen ML-KEM level, and 1 x keygen, sign, verify of ML-DSA-65. Same for `pqc`, `hybrid-x25519` and level 1024 |
| Back-end banner | "ML-KEM back-end: liboqs" (default `auto` picks liboqs first) |
| Independent cross-check | a secret encapsulated by liboqs is decapsulated to the same value by the pure-Python and the OpenSSL back-ends, and the other way round, for every level they support. Three independent implementations agree, so it is the standard algorithm |
| Demo/mock code in the real path | none. `--mock` exists only as an explicit flag for flow tests (`tool_cli_v2.py --mock`); the dashboard and the exe do not use it |

Honest limit: if liboqs fails to load, `auto` falls back to the pure-Python ML-KEM and says so ("NOT the liboqs result"). Check the banner or the dashboard System page.
In `hybrid-qkdsim` the QKD part is a simulation (the ML-KEM part is still real).

## 2. Can it be attacked? What we tested
| Attack | Result | Verdict |
|:--|:--|:--|
| Tamper fuzzing: random bit flips, bursts, truncation, WAV header damage, damaged ciphertext file (120 trials, ECC off and on, signed) | 0 wrong plaintexts. 84 refused, 36 identical (damage missed the hidden bytes or ECC repaired it) | AES-256-GCM + ML-DSA hold |
| Wrong passphrase, wrong sender key, wrong QKD key, missing ct file, ECC mismatch | refused with exit codes 4, 3, 4, 5 (dashboard attack tests) | OK |
| **Statistical and ML steganalysis** (`ml_steganalysis.py`): attacker knows the algorithm (step 6, frame 1024, band 32-512) but not the key; random forest and logistic regression, leave-one-recording-out, 54 windows of 4 s from 6 clips | detection AUC **1.00** (random forest) for a 3,500 B payload **and for a 150 B payload**; logistic regression 0.97 / 1.00; one simple feature (share of coefficients on the QIM lattice) 0.82 / 1.00 | **The embedding can be detected.** Not stealthy |
| Offline guessing of the key-file passphrase (scrypt N=2^15, r=8, p=1, about 74 ms per guess on one core of the check machine) | 8 lowercase letters: about 0.25 years on 1,000 cores; 8 random letters + digits: about 255 years; 12 random characters or 6 diceware words: far beyond reach | Weak passphrases are the weakest point |
| Header search | a blind scan did not find the v2 header (E11, 0 of 20); someone who has the receiver's **public** key can locate the key blob (20 of 20) | Presence can be confirmed by a person who knows the public key; it does not reveal the message |

## 3. What cannot be broken, as far as known
- ML-KEM (FIPS 203) has no known practical attack, classical or quantum, as of our knowledge (June 2026). Shor's algorithm breaks RSA and elliptic curves, not lattice KEMs. The X25519 half of the hybrid mode would fall to a quantum computer, the ML-KEM half would not.
- AES-256-GCM: Grover's algorithm leaves about 128-bit security. Key and nonce: fresh encapsulation per message, random 12-byte nonce, key never reused.
- Machine learning cannot recover keys from ML-KEM or AES; ML attacks apply only to the audio (detection), as shown above.

## 4. Findings and what to say
| # | Finding | Severity | Recommendation |
|:-:|:--|:--|:--|
| 1 | Embedding is detectable by statistical and ML steganalysis even at 150 B | High for secrecy of existence, none for confidentiality | Never claim stealth. Say "the message is confidential and authenticated; its existence can be detected". Already in the README limits |
| 2 | Minimum passphrase length is 8 | Medium | Use 12+ random characters or 6 diceware words. A code change to 12 would change the frozen package: decide after the tag |
| 3 | scrypt N=2^15 (32 MiB) | Low | Acceptable; current guidance suggests N=2^17 for new designs. The file stores N, so it can be raised later without breaking old files |
| 4 | Hybrid combiner hashes `ss_mlkem \|\| ss_x25519` only (no ciphertexts or public keys in the hash) | Low (ML-KEM is IND-CCA, so security rests on it) | Mention as a design note; a future version can follow the X-Wing style binding |
| 5 | Without `--sign`, anyone who has the receiver's public key can send a message that looks valid | By design | Use `--sign` with a pinned sender fingerprint, as the README says |
| 6 | No replay protection: the same stego file extracts again | Low | State it |
| 7 | Python cannot guarantee wiping keys from memory; pure-Python ML-KEM is not constant-time; MSVC-built liboqs warns about constant-time | Low in this setting | Already in the limits; pure Python is validation only |
| 8 | QIM does not survive MP3, resampling, noise | Availability only | Use lossless channels; `--ecc` repairs a damaged burst only |

## 5. Short answer for the viva
The cryptography is the standard ML-KEM and ML-DSA from liboqs, checked three ways (sizes, call counts, cross-implementation). We found no way to read or forge a message without the key, and tampering is always refused. What an attacker, including a machine-learning classifier, **can** do is tell that a file probably contains hidden data. The weakest link in practice is a short passphrase.
 
## Re-run on the project laptop 
On 28 Dec 2026 check_liboqs.py and fuzz_tamper.py were run on the DELL laptop, Windows 10, Python 3.14, liboqs 0.16.0, wrapper 0.16.0.2. Results match the Linux run above: real liboqs calls for ML-KEM and ML-DSA-65, cross-implementation shared secrets equal, tamper fuzzing 0 wrong plaintexts, 47 refused and 13 identical without ECC, 37 refused and 23 identical with ECC. ml_steganalysis.py was not re-run there. 

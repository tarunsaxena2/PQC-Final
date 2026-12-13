# Week 2 Day 5: ring code review of Vaibhav's key layer (tests T1 to T4, T16)

Review rule: a task is done only when it is tested, documented and reviewed by one other member. Write comments in the table, tell Vaibhav the same day.

## T1 to T4 and T16 checklist
| Check | What to look at | Result | Comment |
|---|---|---|---|
| T1 | key agreement at ML-KEM-512, 768, 1024 (both sides get the same 32-byte secret) | | |
| T2 | cross-back-end agreement (liboqs, pure-Python, OpenSSL if exposed); FIPS 203 sizes; same public key from the same 64-byte seed; cross-decapsulation both ways at 768 and 1024 | | |
| T2 sizes | encapsulation key / ciphertext: 800 / 768 (512), 1184 / 1088 (768), 1568 / 1568 (1024); secret 32 B. Confirm against FIPS 203 before you tick | | |
| T3 | corrupted ciphertext gives a different secret and no exception (implicit rejection) | | |
| T4 | HKDF is deterministic; K_AES, K_perm, K_MAC are different; output is 64 B (16 + 16 + 32); hybrid input uses ss together with K_QKD | | |
| T16 | BB84-sim agrees with no eavesdropper; QBER rises with one; sifting, QBER sampling, Cascade-style reconciliation, verification tag, privacy amplification, retries are all covered | | |

## Code checks
- [ ] Active back-end is printed in console, GUI and Excel, and a non-liboqs result is labelled (V7-1)
- [ ] liboqs is the headline back-end, pure-Python is never the headline
- [ ] No raw secret, secret key or shared secret in logs, Excel or JSON
- [ ] zeroise helper exists and is called on ss, dk and derived keys (best effort in Python, the limit is stated)
- [ ] dk is stored passphrase-encrypted (scrypt) by default, no reliance on file mode bits
- [ ] hybrid-qkdsim key file is written once, read by the receiver, and the word simulation is in the file name or text
- [ ] Pure-Python ML-KEM is marked not constant-time
- [ ] pathlib, binary file I/O, no Linux-only calls
- [ ] Interfaces match the frozen spec: keygen(level) -> (ek, dk); encaps(ek) -> (ct, ss); decaps(dk, ct) -> ss; derive_keys(ss) -> 64 B
- [ ] Tests run on Windows with Python 3.14: python -m pytest tests -q

## Summary for Vaibhav
Bugs found: ____  Unclear parts: ____  Reviewed on: ____-__-__  Reviewer: Tarun

# Status for sir, 22 Dec 2026 (Week 5, v8 security hardening)

Draft prepared by Tarun's assistant; Tarun checks it before sending. Timing numbers below come from the booked liboqs window of 22 Dec (median of 3 repeats, DELL laptop, High performance, charger in).

**Done**
- Container v2: no plaintext magic or header, AES-256-GCM, mode, flags, lengths and signature inside the sealed block, key blob masked with a key derived from the receiver public key.
- Sender authentication: ML-DSA-65 signature checked against a pinned key before the file is released; separate exit code (3).
- Tool audio layer: key blob and header at positions derived from the receiver public key; low-payload policy 50 % (provisional); optional Reed-Solomon `--ecc` (RS(255,223)).
- Key layer: ML-KEM with liboqs 0.16.0 (hybrid X25519 default at 768); the test suite no longer stops when liboqs cannot be built.
- Booked timing window done (22 Dec, 3 repeats, median): E2 end-to-end pipeline about 260 to 300 ms for 1 to 32 KiB with ML-KEM-768 (this pipeline still uses container v1), E8 container v2 pack 0.03 to 0.05 ms and unpack 0.03 to 0.05 ms; container overhead 1,162 B (2.25 %), 4,471 B with ML-DSA-65 (8.66 %). Workbook and claims register built; 25 of 55 claims rows still rest on pre-v2 runs.
- Tests: 641 passed, 2 skipped (DELL). Independent review of container v2: draft prepared, Uday to confirm.
- Answers to your questions (ML-KEM vs RSA/AES/DES, passphrase-only attacker, header contents, liboqs use, securing the header): docs/week5/sir_qa.md.

**Honest limits**
- Header position and mask come from the public key: obfuscation, not secrecy. No stealth claim; a simple chi-square test detects plain QIM at 10 %, 30 % and 50 % payload on the tool layer (E9).
- Robustness: no claim about MP3 or resampling; with ECC off, small noise already breaks exact recovery (E7).
- Yatharth's reference layer (stronger design: secret-seeded masked header, sync marker) is described as a design study, not as the tool.

**Still open**
- D1 sign-offs of Uday and Yatharth; Vaibhav's clean-install log (T15) and key-layer tag.
- Exe rebuild after the code freeze; final tag `v2-hardening-final` only after your approval.

**Request:** approval to tag `v2-hardening-final` once the open items above are closed.

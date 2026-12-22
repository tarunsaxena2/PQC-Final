# 6.12c Container v2 (DRAFT by Claude for Uday to edit; numbers only from final_results_v2.xlsx)

> Numbers come from results/v2/e8_median.csv (median of 3 runs, DELL laptop, 22 Dec 2026, liboqs 0.16.0 installed) and notes/week5/container_v2_spec.md. Items still in [brackets] are open (T19 fuzz case count: take it from the test run).

**What changes.** Container v2 has no plaintext magic or header. Mode, flags, lengths and the sender signature sit inside one AES-256-GCM block; the KEM ciphertext and slot are XOR-masked with a SHAKE-256 stream derived from the receiver's public key.

**What the tag covers.** The key blob (KEM ciphertext, slot, sealed length) and the security level are authenticated data; version, mode, flags, signature and payload are inside the ciphertext. Tamper test T18: every single-bit flip is rejected.

**Sender authentication.** ML-DSA signature over a transcript that includes the receiver fingerprint, checked against the pinned sender key before the payload is released. A bad signature gives its own message (exit code 3), and only after the tag has passed.

**Failure behaviour.** One generic message for wrong key, damage and not-a-container; no partial output. Fuzz T19: [cases] cases, seed 2026, [result].

**Cost in time (E8, container only).** Median of 3 runs: pack 0.031 to 0.049 ms and unpack 0.034 to 0.052 ms for 1 to 32 KiB payloads at ML-KEM-768 without signature. A signature-sized field (stand-in, 3309 B) adds bytes and GCM work (pack 0.047 to 0.170 ms) but E8 does not include signing or verification time (see the ML-DSA rows of E1).

**Randomness.** os.urandom for the nonce and the slot filler; fresh KEM encapsulation per message.

**Cost.** Overhead = KEM ciphertext + 74 B + signature; for ML-KEM-768 that is 1162 B unsigned and 4471 B with ML-DSA-65 (8.66 % of a 20 s clip, 2.25 % unsigned). Optional Reed-Solomon (`--ecc`) adds about 14.3 % parity on top.

**Limits stated honestly.**
- Mask and header positions derive from the public key: obfuscation, not secrecy against someone who knows ek and the format (use `--ct-file`).
- ML-KEM ciphertext and X25519 keys are assumed, not proven, to look random after masking. E11 checks the old fixed patterns only, on the reference layer.
- The amount of embedded data is visible; payload length is not padded.
- Trial decryption costs one attempt per allowed mode.
- Signatures cost capacity (see the overhead table).
- Python cannot wipe key buffers (best effort).
- Container tests use a stand-in signer; the real ML-DSA path is covered by Vaibhav's tests and the facade tests.
- No claim of stealth or resistance to MP3 re-encoding.

**Review result.** See notes/week5/v2_review_report.md (12 items, draft; header-seed inconsistency to resolve).

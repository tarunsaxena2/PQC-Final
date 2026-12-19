# 6.12c update (container v2) - numbers only from final_results_v2.xlsx, never from memory

1. What v2 changes: no plaintext magic or header; mode, flags, lengths and signature inside the AES-256-GCM block; key blob masked.
2. What the tag covers: key blob, level, mode, flags, signature, payload (T18: every bit flip rejected).
3. Sender authentication: ML-DSA signature over a transcript that includes the receiver fingerprint; checked against the pinned key before the file is released; separate error message.
4. Failure behaviour: one generic message for wrong key, damage and not-a-container; no partial output; fuzz results T19 (cases, seed 2026).
5. Randomness: os.urandom for the nonce and the slot filler; fresh KEM encapsulation per message (reference Vaibhav's checks).
6. Limits to state honestly:
   - mask and position seed derive from the public key: no secrecy against someone who knows ek and the format (use --ct-file);
   - ML-KEM ciphertext and X25519 keys are assumed, not proven, to look random after masking; E11 checks the fixed old pattern only;
   - the amount of embedded data is visible; payload length is not padded;
   - trial decryption costs one attempt per allowed mode;
   - signature costs capacity (use the overhead table); Python cannot wipe memory (best effort);
   - tests use a stand-in signer at container level; the real ML-DSA path is covered by Vaibhav's tests and the facade tests.
7. Review result: the pass/fail table from v2_review_report.md and what was fixed.
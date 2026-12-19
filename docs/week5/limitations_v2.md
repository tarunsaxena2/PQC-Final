# Limitations note v2 (Week 5, D5) - state on 16 Dec 2026

1. **Windows only, Python 3.14.** Tests (462 at the last full run), the exe and the clean install are on Windows 10. The Linux runs in the
   development notes were extra checks, not the platform.
2. **Container v1 and v2 exist side by side.** v1 (default) has the plaintext `PQCS` magic and a signature side file. v2 (`--container v2`)
   has no magic, AES-256-GCM and the signature inside the encrypted block.
3. **v2 key blob is not yet placed by key.** The audio layer still writes it at the first fixed positions; `header_seed(ek)` placement
   (Yatharth) is pending. So v2 removes the magic value but the position pattern is still a fingerprint.
4. **Key layer v2 is Vaibhav's** (`session_v2.py`, `sender_auth.py`): 32-byte k_aes and 16-byte k_perm per candidate mode, signing keys `.sigvk` / `.sigsk.enc`.
   Container v1 mode still uses the older side-file signature and `sign_keys_v2.py`.
5. **Signature covers embedded bytes, not the waveform.** Small audio changes that QIM tolerates are not detected. The receiver must get
   the sender's fingerprint over a trusted channel and pin it (`pin-add`); the tool then uses only the pinned key. If the receiver pins a wrong
   fingerprint, nothing protects them.
6. **Signing costs payload.** An ML-DSA-65 signature is about 3.3 KB inside the container.
7. **`--ct-file` does not save capacity.** The container v2 key blob has a fixed length, so random bytes take the ciphertext's place.
8. **v2 mode is hidden**, so a missing QKD key file shows as an authentication failure (exit 4) with a hint, not as a missing-file error.
9. **ML-DSA needs liboqs with ML-DSA-65.** Without it `sign-keygen`, `--sign` and `--verify` stop with a clear error (exit 2).
10. **Simulated QKD is a simulation**, not quantum security. **Headline numbers use the liboqs back-end**; the pure-Python fallback is labelled
    "NOT the liboqs result" and is not constant-time.
11. **Timing numbers** are valid only for their booked window (machine, power plan, date in the `Run_Info` sheet). Claims that rest on pre-v2
    runs are flagged in `claims_register_v2.csv`.
12. **The .exe** (`tools\build_exe_v2.bat`) is one file of about 70 MB, command line only (no dashboard or window app). It was built and a
    full round trip (keygen, hide with `--ct-file --sign`, extract with `--verify`) was run on Windows 10 with Python 3.14 (first key format; re-check
    after the key layer v2 change). It bundles the
    `oqs.dll` of the machine that built it.
13. **Signing-key passphrase** protects the `.sk` file (scrypt + AES-GCM); a lost passphrase cannot be recovered. **Mock mode** (`--mock`)
    has no cryptography and exists for flow tests only.
14. Key buffers are wiped on a best-effort basis only (Python bytes copies cannot be wiped).
15. **Header position (V8-1).** With container v2 the key blob is embedded at positions derived from the receiver public key (`header_seed(ek)`), not at the first fixed positions. A scanner that does not know which receiver key was used finds no pattern (E11); someone who knows the receiver public key can compute the positions. It is not an encryption of the position.
16. **Low-payload policy (V8-4).** At most 50% of the clip capacity may be used (header, signature and payload together). The 50% is a provisional policy value, not a measured optimum; the E5/E9 reruns at several fractions have not been run. Reed-Solomon / sync marker (V8-6) is not implemented yet, so small damage or trimming of the stego can still break extraction.

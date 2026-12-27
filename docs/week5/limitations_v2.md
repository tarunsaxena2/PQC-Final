# Limitations note v2 (Week 5, D5) - state on 16 Dec 2026

1. **Windows only, Python 3.14.** Tests (over 640 at the last full run), the exe and the clean install are on Windows 10. The Linux runs in the
   development notes were extra checks, not the platform.
2. **Container v1 and v2 exist side by side.** v1 (default) has the plaintext `PQCS` magic and a signature side file. v2 (`--container v2`)
   has no magic, AES-256-GCM and the signature inside the encrypted block.
3. **v2 key blob placement.** Delivered: the audio layer places the blob at positions from `header_seed(ek)` (point 15). The seed comes from the public receiver key, so this is obfuscation only, not secrecy.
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
16. **Low-payload policy (V8-4).** At most 50% of the clip capacity may be used (header, signature and payload together). The 50% is a provisional policy value, not a measured optimum; the E5/E9 reruns at several fractions have not been run.
17. **Reed-Solomon (V8-6) is optional.** `--ecc` (container v2, on both hide and extract) stores header and body with RS(255,223) parity: up to 16 wrong bytes per 255-byte block are corrected, light noise of one sample level is recovered in tests. It costs about 12.5% of the capacity, and the receiver must pass `--ecc` too (it is not signalled in the file, because a flag would be a fingerprint). The keyed **sync marker** is not implemented, so trimming, resampling and MP3 are still not survived.
18. **Two audio layers.** The tool uses `audio_v2.py` (+ optional `--ecc`). Yatharth's reference layer (`audio_v2_ref.py`: sync marker, always-on RS nsym=16, 30% policy, 44.1 kHz only) is evaluated in E5/E7/E9/E11 but is not plugged into the tool; those results describe the reference layer (`docs/week5/yatharth_audio_status.md`).
 
## Timing scope (added before the final tag) 
- Pipeline timing (E2, sheets Pipeline and Pipeline_Raw_Trials) was measured on container v1 (CBC + HMAC), not on container v2. Do not quote it as v2 end-to-end timing. 
- Container timing (E8) is container v2. results/v2/e8_median.csv is pack/unpack only with a stand-in signature field. results/v2/e8_full_median.csv is end-to-end with real ML-DSA signing. 
- Booked machine: vaibhav-laptop, i5-12450H, 27 Dec 2026. The DELL run of 22 Dec and results/v2/sign_timing_desktop-92f7jh7_20261223.csv are not from the booked machine and are not headline numbers. 
- Sheets E5, E6, E7, KeyExchange and QBER_Sweep are PRE-V2 and are not v2 results. 

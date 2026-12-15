# Limitations note v2 (Week 5, D5)

1. **Windows only, Python 3.14.** Tested here on Linux; the Windows run (pytest, T15 clean install) is done by Tarun / Vaibhav.
2. **Signature = side file.** `--sign` writes `<stego>.sig`; the signature is over the embedded bytes (real header + body), not
   over audio samples. Small audio changes that QIM tolerates are NOT detected by the signature; the AES MAC/tag and ML-DSA
   protect the embedded data, not the waveform. A signature field in the container waits for container v2.
3. **`--ct-file` does not yet save capacity.** The header holds a random placeholder of the same length. True saving needs container v2.
4. **Plaintext magic `PQCS` stays** in container v1 (recorded since Week 1 Day 5). Removing it is Uday's container v2.
5. **ML-DSA needs liboqs with ML-DSA-65.** Without it, `--sign` / `--verify` / `sign-keygen` fail with a clear error (exit 2).
6. **Simulated QKD is a simulation**, not quantum security.
7. **Headline numbers are the liboqs backend.** The pure-Python fallback is labelled "NOT the liboqs result".
8. **Timing numbers** are valid only for the booked window they came from (machine, power plan, date in `Run_Info`). Claims
   that rest on pre-v2 runs are flagged in `claims_register_v2.csv`.
9. **Signing key passphrase** protects the `.sk` file (scrypt + AES-GCM); a lost passphrase cannot be recovered.
10. **Mock mode** (`--mock`) has no cryptography; it exists for flow tests only.

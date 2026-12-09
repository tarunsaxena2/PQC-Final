# Week 2 Day 2: derive_keys, modes, hybrid combiner, X25519 mode, BB84-sim

## Done
- `derive_keys` (64 B = K_AES 16 + K_perm 16 + K_MAC 32) was frozen in Week 1; the HKDF info string is `pqc-stego-v1`, so the first 32 B equal the old script's K_AES and K_perm.
- `modes.py`: `derive_for_mode(mode, ss, qkd_keyfile=None)` for `pqc`, `hybrid-x25519`, `hybrid-qkdsim`. `hybrid-qkdsim` without a readable simulated-QKD key file fails cleanly.
- Hybrid combiner: ML-KEM + BB84-sim is `derive_keys(ss, k_qkd)` with input `ss || K_QKD` (a benchmark scheme in E1 and E2); the extractable version is `hybrid-qkdsim` with the key file.
- `hybrid_x25519.py` (V6): ek blob 1216 B (ML-KEM-768 ek + X25519 public), ct blob 1120 B (ML-KEM ct + sender's ephemeral X25519 public), combined 32 B secret by HKDF over both secrets.
- `bb84_sim.py`: the benchmark script's BB84 simulator plus an intercept-resend eavesdropper option and Bob's key, for T16. With eve off and seed 42 it gives the same key as the original script.

## Interface gap to settle with Uday and Tarun (decide before integration day)
In `hybrid-x25519` mode the ciphertext is 1120 B, but `container.header_encode` accepts exactly 1088 B at level 2. Options: (a) the header allows 1088 + 32 B when the mode byte says hybrid-x25519, or (b) the sender's 32-byte X25519 public key travels in a separate small file. A test (`test_header_must_allow_1120_byte_ciphertext`) records this as an expected failure until it is decided. Changing the header needs all four members' agreement.

## Simulator behaviour worth knowing (for E1, E4 and the report)
The simulator's verification tag fails in about 13% of sessions at 2% channel error (residual errors after the Cascade-style passes), so the exchange retries. The retries add classical bytes and time. The regression log shows this. Do not describe BB84-sim as "always succeeds first time".

# Key layer: 2 slides for the merged deck (replace slide 5) - Vaibhav

Format: plain text for the deck owner. Numbers are from `results/vaibhav/v2/e1_v2_vaibhav-laptop_20261216.json` (liboqs 0.16.0, High performance power plan, 30 trials).
Figure for slide 1: `report/figures/vaibhav_fig_3_6_key_hierarchy_v2.png`. Figure for slide 2: `report/figures/vaibhav_fig_6_12a_v8_sender_auth.png`.

---

## Slide 5a: Key exchange and key hierarchy

**Title:** ML-KEM key exchange, one secret, five keys

- ML-KEM-768 on liboqs: 0.65 ms for keygen + encaps + decaps; 2,272 B on the wire (public key 1,184 B + ciphertext 1,088 B); only the ciphertext goes into the audio.
- Three modes: `pqc`, `hybrid-x25519` (default: X25519 + ML-KEM-768, secure if either half holds), `hybrid-qkdsim` (simulated QKD key, a simulation).
- HKDF gives each purpose its own key: K_AES 32 B (AES-256-GCM), K_perm, K_MAC (optional cipher); K_hdr and K_sync are derived but reserved. The mode and level are bound into every key.
- Honest comparison: PQC sends MORE bytes than the BB84 classical channel; its advantage is no quantum hardware, no distance limit, software deployment.

**Speaker notes.** Key exchange runs once per message. ML-KEM is a NIST standard (FIPS 203). We measured it on the real liboqs library, not a toy. The secret is never used directly: HKDF turns it into separate keys, so the encryption key, the key that scatters the bits over the audio and the integrity key can never be confused. The BB84 side is a software simulation for comparison only; we do not call it quantum security. If asked "why not QKD": it needs dedicated hardware and links and has distance limits; ML-KEM runs on an ordinary laptop. If asked "why more bytes": that is the price; we say it openly.

---

## Slide 5b: Who sent it? Sender authentication

**Title:** ML-DSA signature and a pinned key

- Problem: a key exchange does not say who the sender is; anyone can build a valid file for the receiver.
- Fix: the sender signs the container with ML-DSA-65 (post-quantum signature); the receiver pins the sender's key after comparing its fingerprint by voice or in person.
- Cost: signature 3,309 B (6.4 % of a 20 s clip); sign 2.2 ms, verify 0.6 ms (mean, 30 trials).
- Demo: right sender accepted; wrong sender, changed file, unpinned name or wrong fingerprint all rejected (exit code 3 or 4, no output file).
- Limits: if the receiver pins a wrong fingerprint or the signing key is stolen, nothing protects them; no revocation.

**Speaker notes.** Show `sign-keygen`, `pin-add`, `hide --sign`, `extract --verify`. Then repeat the extract with a different pinned sender: it fails with "sender signature is not valid" and writes no file. Say clearly that the trusted fingerprint step is part of the security, not a detail. If asked about signing time varying: ML-DSA signing repeats an internal step until a candidate is accepted, so its time varies; verification is stable.

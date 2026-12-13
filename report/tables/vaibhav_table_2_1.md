# Table 2.1 BB84 (QKD) compared with ML-KEM

| Aspect | BB84 / QKD | ML-KEM-768 |
|---|---|---|
| Special hardware | dedicated quantum hardware and links [NSA, NCSC] | none: runs on ordinary CPUs [NCSC] |
| Distance | limited by channel loss; trusted nodes beyond that (see QKD note part B) | no distance limit; works over any network |
| Authentication | needs a separate quantum-resistant authentication of the classical channel [NCSC] | the exchange alone does not authenticate: sign the public key with ML-DSA (demo in 6.12a) |
| Bytes exchanged (measured here) | about 649 B of classical traffic per exchange (mean, 100 trials, software simulation) | 2272 B = public key 1184 B + ciphertext 1088 B (ML-KEM-768); more than BB84 |
| Photons / qubits (measured here) | 2048 qubits per session x 1.14 sessions on average (simulated) | none |
| Cost and deployment | special equipment raises infrastructure cost [NSA]; slow to deploy | software update; library installation |
| Trust and standards | NSA does not recommend QKD for national security systems [NSA]; NCSC does not support it [NCSC] | NIST FIPS 203 (August 2024) [1] |

PQC sends more bytes than the BB84 classical channel; its advantage is no quantum hardware, no distance limit and software deployment. The BB84 row is a software simulation, not quantum security. [NSA] and [NCSC] facts: confirm the wording on the NSA and NCSC pages before citing.

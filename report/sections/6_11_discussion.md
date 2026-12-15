# 6.11 Discussion (draft from the frozen workbook)

**What the results show.** ML-KEM-768 with liboqs finishes a full key exchange in 0.622 ms (E1) and adds 0.5 to 0.6% of the end-to-end pipeline time (E2, rho = 0.0049 to 0.0056). The pipeline takes 129 to 150 ms, almost all of it embedding and extraction in the audio layer. Extraction is lossless: BER is 0 in every E2 cell. Key exchange is therefore a very small part of the latency, and the argument for PQC is not speed over the BB84 simulation. The BB84 simulation is also fast (0.718 ms) because it is classical code.

**What PQC costs.** PQC sends more bytes than the BB84 classical channel: 2,272 B for ML-KEM-768 (public key 1,184 B + ciphertext 1,088 B) against 648 B for BB84-sim in E1, about 3.5 times as much, and 13.87% of a 16 KiB payload against 3.96%. Only the 1,088 B ciphertext is embedded; the public key travels in advance. Container v1 adds 1,163 B for a 1 KiB payload (header 1,099 B, IV, padding and a 32 B tag), 2.25% of a 20 s clip's capacity (E8).

**What PQC gives.** No quantum hardware, no distance limit and a software deployment that runs on an ordinary Windows machine, with a NIST standard (FIPS 203). The sourced QKD note (hardware, distance, deployment) replaces the earlier qualitative argument here: [insert merged QKD note paragraph]. Position papers by national agencies conclude that QKD currently suits only niche use cases and that PQC can be deployed on classical hardware.

**Back-ends.** Only liboqs rows are headline. Pure-Python is about 14 times slower and not constant-time; OpenSSL rows are not headline. liboqs rows create a new context per call, so liboqs against OpenSSL is not a pure library comparison.

**Hybrid.** Hybrid (ML-KEM-768 + BB84-sim) costs 1.499 ms (E1) and rho 0.0105 to 0.0126, and puts 2,920 B on the wire. It is a benchmark scheme; hybrid-qkdsim in the tool reads a simulated key file. A simulation is never described as quantum security.

**BB84-sim.** E4: success rate 100% up to 9% QBER, 90% at 11% and 0% at 13%, so the simulator aborts near the usual threshold of about 11%. This is a property of the simulation.

**Limits.** One Windows machine, no Linux or embedded test; no authentication from key exchange alone; QIM breaks under MP3, resampling and trimming; fixed plaintext magic in the header; key wiping is best effort in Python.

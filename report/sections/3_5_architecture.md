# 3.5 Architecture

The tool is built in four layers. Each layer has one owner, one frozen interface and a stub, so that every layer could be built and tested alone and the layers were joined on one integration day. Figure 3.5 shows the layers and Figure 3.6 the key hierarchy.

| Layer | Responsibility | Main modules |
|---|---|---|
| Key layer | ML-KEM key exchange on three back-ends, the three modes (`pqc`, `hybrid-x25519`, `hybrid-qkdsim`), the BB84 simulation, HKDF key schedule, the receiver key files, sender authentication (ML-DSA, key pinning), key wiping | `code/key_layer/` (`selector`, `keygen_tool`, `hybrid_x25519`, `bb84_sim`, `keys_v2`, `session_v2`, `sender_auth`, `dk_storage`) |
| Container layer | The byte layout that is hidden: key blob, AES-256-GCM sealed block, signature inside the block, integrity checks, clean failure | `code/container_v2.py`, `container_v2_glue.py` (container v1 is kept for comparison) |
| Audio layer | Keyed permutation of the bits, QIM embedding in DCT coefficients with dither, capacity, WAV input and output | `code/audio_layer/` |
| Tool layer | Facade, command line, graphical interface, benchmark harness, workbook and packaging | `code/facade_v2.py`, `tool_cli_v2.py`, `gui_real.py`, `pqc_stego_benchmark.py` |

**Hide (sender).** The facade asks the key layer for one fresh encapsulation to the receiver's public key (`sender_session_keys`). The key layer returns the KEM ciphertext and two keys for the chosen mode: K_AES (32 B) and K_perm (16 B). The container seals the file with K_AES, signs it first if `--sign` is used (`Signer.sign`), and returns the key blob and the sealed block. The audio layer scatters the sealed block over the cover audio with K_perm and writes the stego WAV.

**Extract (receiver).** The facade reads the key blob, asks the key layer for the candidate keys of every possible mode (`receiver_candidate_keys`, which opens the receiver's passphrase-protected private key), and the container tries each candidate against the AES-GCM tag; the right mode is the one that authenticates. If `--verify` is used, the signature is then checked against the pinned sender key (`PinnedVerifier.verify`), and the file is written only if everything passed.

**Trust boundaries.** The receiver's private key and the sender's signing key never leave their passphrase-protected files; all keys derived from the shared secret live in memory for one operation and are wiped on a best-effort basis. The stego file and the key blob are public by design; everything secret is derived from the KEM secret or stored encrypted.

**Interfaces.** The key layer offers `keygen`, `encaps`, `decaps` and `derive_keys` (frozen in Week 1), and since Week 5 `sender_session_keys`, `receiver_candidate_keys`, `Signer` and `PinnedVerifier`. The container and the facade call only these. The three back-ends sit behind one selector, so a result always carries the name of the back-end that produced it, and any result that did not come from liboqs is labelled as such.

**Failure behaviour.** Every layer fails with a plain message and no partial output: a wrong passphrase, a wrong key, a changed byte, a missing QKD key file, an unpinned sender and a payload that is too large each end the command with its own exit code (Section 5.7).

*Figure 3.5 (architecture) is drawn by the tool-layer owner; Figure 3.6 (key hierarchy) is `report/figures/vaibhav_fig_3_6_key_hierarchy_v2.png`.*

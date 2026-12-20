# Audio chapters: text to update for v2 (4.5 to 4.7, 5.4, 5.5, 6.9) - Yatharth

> **DRAFT - DO NOT SUBMIT: numbers come from the reference layer, not the ported real layer. Rerun Day 4 on the real layer and rebuild.**

Replace the v7 statements listed in "Remove" and add the "New text". Numbers come from results\v2 and docs\v8.

## Remove or rewrite
- Any sentence saying the header has a magic value or sits at fixed positions.
- The capacity figure 51,652 B for a 20 s clip. Reference-layer figure now: 12888 B. **Recompute it from your real layer.**
- Any sentence saying small bit damage or a trimmed start scrambles the permutation (V8-6 handles these).

## New text: V8-1 keyed, masked header
The receiver first obtains the shared secret (KEM ciphertext is sent separately), derives K_hdr, K_perm and K_mask with
separate HKDF labels, and reads the 8-byte header from the first 64 slots of a permutation seeded by K_hdr. The header
is XOR-masked with a key-derived stream, so it contains no fixed bits. The body uses a second permutation, seeded by K_perm,
over the remaining slots. Header layout: version (1 B), mode (1 B), flags (1 B), reserved (1 B), payload length (4 B).

## New text: V8-6 sync marker and Reed-Solomon
Frame 0 is a guard frame. Frame 1 carries a 64-bit marker derived from K_hdr. The extractor tries every sample offset from
0 to N (512) and takes the best Hamming match (at most 8 wrong bits). The body is Reed-Solomon coded with nsym=16, correcting up
to 8 wrong bytes per 255-byte block. ECC sits outside the container. Capacity cost:

| Container B | Coded B | Extra B | Overhead |
|---|---|---|---|
| 1024 | 1104 | 80 | 7.8% |
| 4096 | 4384 | 288 | 7.0% |
| 16384 | 17488 | 1104 | 6.7% |

Limits: substituted bit errors and start trims below N samples are recovered. End trims and inserted samples fail cleanly
(SyncError or EccError).

## New text: V8-4 low-payload policy and input validation
Payloads above 30% of capacity are rejected before embedding (20 s clip: capacity 12888 B, limit 3866 B). Only mono,
16-bit integer PCM at 44.1 kHz is accepted. Float, stereo, 8/24-bit, other sample rates, damaged files and clips above the clipping guard are
rejected with a clear error, and the output file is written atomically so a failure leaves no partial file. Covers are single-use
(hash registry, docs/v8/private_cover_rules.md).

## 6.9 Robustness (E7), v2 rerun
| Attack | Parameter | Recovered | Errors |
|---|---|---|---|
| none (control) | - | 10/10 | {} |
| gaussian noise | sigma=1 | 10/10 | {} |
| gaussian noise | sigma=3 | 10/10 | {} |
| gaussian noise | sigma=10 | 0/10 | {'SyncError': 10} |
| start trim | 1 sample | 10/10 | {} |
| start trim | 100 samples | 10/10 | {} |
| start trim | 511 samples | 10/10 | {} |
| start trim | 1000 samples | 0/10 | {'SyncError': 10} |
| end trim | 512 samples | 0/10 | {'HeaderError': 10} |
| end trim | 1 s | 0/10 | {'HeaderError': 10} |
| resample | 44.1k-22.05k-44.1k | 7/10 | {'EccError': 3} |
| resample | 44.1k-48k-44.1k | 2/10 | {'EccError': 5, 'HeaderError': 3} |
| amplitude scale | x0.9 | 0/10 | {'HeaderError': 10} |
| MP3 128 kbps | ffmpeg | 0/10 | {'HeaderError': 10} |

Recovered unchanged: none (control) (-), gaussian noise (sigma=1), gaussian noise (sigma=3), start trim (1 sample), start trim (100 samples), start trim (511 samples).
Not recovered: gaussian noise (sigma=10), start trim (1000 samples), end trim (512 samples), end trim (1 s), amplitude scale (x0.9), MP3 128 kbps (ffmpeg).
Partial: resample (44.1k-22.05k-44.1k): 7/10, resample (44.1k-48k-44.1k): 2/10.
Skipped: none.
Report the failures plainly. QIM is fragile to heavy processing.

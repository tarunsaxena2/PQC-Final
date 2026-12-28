# Report text for the shipped (tool) layer: 6.12b and Table 4.2 (DRAFT by Claude, 22 Dec 2026)

> Drafted from results/v2_tool and results/v2 on main. Yatharth owns 6.12b and Table 4.2: he checks it and takes over the final wording. No stealth claim, no MP3 claim.

## 6.12b Steganographic detectability (shipped audio layer, audio_v2.py)

Layer under test: the tool audio layer (`code/audio_layer/audio_v2.py`, reached through `tools/layer_tool.py`) on 5 real clips; header bytes are a stand-in (known magic plus random bytes), ECC is off. Results of the reference design (`audio_v2_ref.py`, results/v2) are a separate evaluation of a stronger design and are not tool numbers.

**What the tool does.** The header and key blob sit at positions derived from `header_seed(ek)`; there is no fixed position and no plaintext magic. The seed comes from the receiver's public key, so this is obfuscation: anyone who knows `ek` can find the header.

**E11 (fixed-pattern scan, 20 files).** A blind scan of the fixed region and of the whole stream found no magic (0 of 20); a scan with a wrong `ek` found none (0 of 20). A scan with the right `ek` (an informed observer) read the header in 20 of 20 files. The positive control (the v1 layout with a fixed magic) was flagged 20 of 20. Mean header bits inside the old fixed region: 0.0214.

**E9 (chi-square lattice test).** Covers: 0 of 5 flagged. Stego: 5 of 5 flagged at each payload fraction (10 %, 30 %, 50 % of the body limit), 15 of 15 in total. Mean chi-square for stego rises with the payload: about 5,100 (10 %), 46,000 (30 %), 128,700 (50 %). So plain QIM is detectable by this simple test on the tool layer, and the report makes no claim of undetectability. The threshold |c|/step >= 5 is Yatharth's choice and is stated in the report.

**E5 (imperceptibility, 5 clips x 30 trials = 150 per fraction).** Mean PSNR 92.6 to 92.9 dB at 10 %, 89.5 to 89.9 dB at 30 %, 87.1 to 87.5 dB at 60 % and 85.6 to 86.0 dB at 90 % of the body limit. BER 0 and 0 failures in all 600 trials. A lower payload changes the audio less. PSNR is not evidence against detection (see E9).

**E7 (robustness, ECC off, 10 attempts per attack).** Control 10 of 10 recovered. No attack gives an exact recovery: Gaussian noise sigma=1 mean BER 0.6 %, sigma=3 32 %, sigma=10 50 %; start trim of 1 sample 44 %; resampling 3.5 to 5.7 %; amplitude x0.9 26 %; MP3 128 kbps 30 %. In the real tool the GCM tag turns each of these into a clean failure. `--ecc` is not part of this test.

**Limits (state all of them).**
- Header seed from the public key: obfuscation, not secrecy (E11 informed observer, 20 of 20).
- E11 header is magic plus random bytes, not the real key-blob format; a clean scan does not prove that no detector exists (E9).
- E5 and E7 use a 1,088 B stand-in header and ECC off. `capacity_B` in the E5 files is the body limit under the 50 % policy (24,742 B for 20 s), not total capacity (51,660 B).
- A cover must not be reused (registry on one machine only).
- Results come from the stated Windows machine only.

## Table 4.2 (v2, shipped layer)

| Item | Value |
|---|---|
| Machine (timing) | Intel Core i5-5300U 2.30 GHz, 2 cores / 4 threads, 7.63 GiB RAM, Windows 10 (10.0.19045), High performance power plan, charger plugged in |
| Python / numpy / scipy | 3.14.0 / 2.5.5 / 1.18.1 |
| cryptography / liboqs-python / liboqs | 50.0.2 / 0.16.0.2 / 0.16.0 |
| Timing window | 3 repeats, median, 22 Dec 2026, preflight passed (CPU 3 to 4 %), results/v2/raw |
| Audio layer | `audio_v2.py` (tool), optional `--ecc` RS(255,223), 32 parity bytes per 223 |
| Embedding policy | `MAX_EMBED_FRACTION = 0.5` (provisional); capacity of a 20 s clip 51,660 B raw, cap 25,830 B |
| Max payload, ML-KEM-768, 20 s | 24,668 B unsigned, 21,359 B with ML-DSA-65; with `--ecc` 21,372 B and 18,063 B |
| Container overhead, ML-KEM-768 | 1,162 B unsigned (2.25 %), 4,471 B with ML-DSA-65 (8.66 %) |
| Clips (E5, E7, E9, E11) | 5 real clips (music1, music3, speech1, speech2, speech3); music2 skipped (peak above the clipping guard) |

Yatharth's E5/E7/E9/E11 runs were made on his own machine (docs/v8/report/table_4_2.md lists Windows 11, Python 3.14.10, cryptography 51.0.0); give that machine in a separate row and do not mix it with the timing machine.

## Caveat for the timing numbers (do not skip)
The E2 pipeline numbers (Pipeline sheet) come from the benchmark pipeline: key layer + **container v1 (CBC + HMAC)** + audio layer, synthetic 20 s carrier (see meta.notes in results/v2/e2_dell-laptop_20261222.json). They are a median of 3 repeats in a booked window, but they do not time the v2 container or the v2 facade end to end. The cost of the v2 container alone is E8 (container only, stand-in keys, no signing time). Write it that way; an end-to-end v2 timing through the facade has not been measured.

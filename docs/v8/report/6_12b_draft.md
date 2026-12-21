# 6.12b Steganographic detectability (v2 draft, Yatharth)

> **DRAFT - DO NOT SUBMIT: numbers come from the reference layer, not the ported real layer. Rerun Day 4 on the real layer and rebuild.**

Layer under test: reference audio layer (audio_v2_ref.py), NOT the ported real layer. Clips: real clips.

## Scope
This section covers what an observer who has only the stego WAV file can learn. In the v7 submission the container
began with a plaintext magic value at fixed positions, so any observer who knew the format could confirm that a
file carries hidden data. v2 removes that.

## What changed in v2
- **No plaintext magic (V8-1).** The 8-byte audio header (version, mode, flags, payload length) is XOR-masked with a
  key-derived stream and embedded at slot positions taken from a permutation seeded by K_hdr, so it has no fixed
  position and no fixed bits.
- **Key-derived sync marker (V8-6).** A 64-bit marker derived from K_hdr lets the extractor re-align. Because it is
  derived from the key, it is not another fixed pattern.
- **Unused slots are filled with random bits**, so the occupied and unoccupied parts of the data region look alike.
- **KEM ciphertext travels outside the audio** (separate file, as in the v2 facade design). The audio then carries no
  recognisable key-exchange blob. The existence of that separate file is itself observable and is a limitation.

## Results
**E11 (fixed-pattern scan).** A keyless scan of 20 stego files found no fixed magic (5 patterns, all 8 bit alignments) and no byte position that was identical in all files over the first 256 bytes. The same scanner flagged 20 of 20 control streams that did contain a fixed magic, so the scan is able to detect one.

**E9 (statistical steganalysis).** The chi-square lattice test flagged all 15 of 15 stego files and all 5 of 5 cover files. It therefore does not separate cover from stego on these clips. This report makes no claim of undetectability, and it makes no claim of detectability from this test either. Stronger detectors were not evaluated.

**E10 (CNN steganalysis).** ﻿E10 can run: wheel found for Python 3.14.10 (torch, tensorflow), checked 2026-12-20. Build the CNN only if time remains; otherwise list it as future work.

**E5 (imperceptibility).** Over 5 clips and 30 trials per clip, mean PSNR was between 77.8 and 78.1 dB
and mean SNR between 48.1 and 62.5 dB. Maximum mean BER was 0.00e+00 with 0 failed extractions.
These figures describe signal distortion, not resistance to statistical detection.

## Remaining limitations (state these in the report)
- A scan that finds no fixed pattern does not prove that no detector exists. E9 shows what one simple detector does.
- Unused slots hold random bits, so distortion and detectability do not fall when the payload is smaller. The low-payload
  limit (V8-4) gives headroom against bit errors and clipping. It is not a stealth measure.
- Reusing a cover lets an observer compare two files and locate the data. The tool keeps a hash registry of used covers
  on one machine. It cannot see covers used elsewhere or re-encoded copies (docs/v8/private_cover_rules.md).
- Sender authentication is handled in the key layer (6.12a), not in the audio layer.
- Results come from the stated Windows machine only.

# Capacity: 51,660 B or 51,652 B for a 20 s clip (team decision needed)

## What the code does (read from pqc_stego_benchmark.py)
- capacity_bits = (n_samples // FRAME) * (HI - LO). For 20 s that is 861 frames x 480 bits = 51,660 bytes. This is what the console prints.
- The Summary sheet stores capacity_bytes as cap // 8 - 8 = 51,652. The 8 is a fixed constant in run_all().
- The benchmark pipeline builds its bit stream with build_bits(): a 4-byte length prefix, then IV (16 bytes) and AES-CBC ciphertext. The prefix there is 4 bytes, not 8. So the "8-byte prefix" explanation does not match this script. Nobody has shown where the 8 comes from.
- Yatharth's audio-layer capacity() has no length prefix and gives 51,660 B. The length is in the container header.

## Tarun's vote (the decision is the team's, Yatharth owns the audio layer)
Define capacity as the raw embeddable bytes of the audio layer: frames x 480 / 8 = 51,660 B for 20 s. Report header, MAC, IV and padding as overhead, separately.
Why: it is what the real tool computes, it needs no hidden constant, and the 2.2% overhead figure does not change at one decimal.

## What changes if 51,660 B is chosen
| Where | Change |
|---|---|
| Plan and report | 51,652 becomes 51,660 (Table 4.2, 6.12d percentage, Section 4.7 is already 51,660) |
| Workbook / script | one line in run_all(): res["meta"]["capacity_bytes"] = int(cap // 8) - 8 becomes int(cap // 8). Re-run any run that is quoted |
| Claims register | rows that quote the capacity |
Not changed until the team decides.

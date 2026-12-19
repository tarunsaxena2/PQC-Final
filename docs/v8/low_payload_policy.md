# V8-4 Low-payload policy (Yatharth)

## Rule
Payload (container bytes) must be at most MAX_FRACTION of capacity. Default MAX_FRACTION = 0.30.
Larger payloads are rejected with PolicyError before anything is embedded; no output file is written.

## Why 30% (suggested, confirm with E9)
- E9 compares cover and stego at 10 / 30 / 63% of capacity; 30% is the middle point and leaves
  headroom for the ECC parity (about 6.7%) and the signature field (ML-DSA-65 about 3.3 KB).
- A 20 s clip gives roughly 30% x capacity (see policy_table.txt for the measured figure).
- If E9 shows the 30% point is detectable and 10% is not, lower the default and re-run T20.

## Limits we state honestly
- In the reference layer unused slots hold random bits, so distortion does not drop with payload.
- Policy is a software check; it cannot stop a user from embedding other ways.

## Input validation (T21)
Accepted: mono, 16-bit integer PCM, 44.1 kHz WAV.
Rejected with AudioFormatError: float audio, stereo/multichannel, 8/24/32-bit, other sample rates,
damaged files, clips with peaks above the clipping guard.

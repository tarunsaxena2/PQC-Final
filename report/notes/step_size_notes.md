# Step-size notes (feeds E6)
Author: Yatharth Raghuvanshi | Status: DRAFT | These are hypotheses for E6 to test, not results.

## Sources read (fill after opening them)
- Chen and Wornell (QIM): title/year/DOI checked on source page: ____
- Ahmed et al. (DCT): title/year/DOI checked on source page: ____

## Values in the code (pqc_stego_benchmark.py)
FRAME N = 1024, band LO = 32 to HI = 512 (480 coefficients per frame), DELTA = 6.0 (provisional until E6).

## 1. QIM in one paragraph
Bit 0 maps to even multiples of DELTA, bit 1 to odd multiples. Embedding moves the coefficient to the nearest multiple with the right parity. Extraction rounds coef/DELTA and takes the parity. No original clip is needed. (Confirm wording against the paper, cite page: ____)

## 2. Step size and robustness
Hypothesis: larger DELTA gives a wider decision margin (DELTA/2), so more noise is tolerated. Link to Eq. 4.20. Source/page: ____

## 3. Step size and distortion
Hypothesis: larger DELTA gives larger embedding error, so PSNR falls. Relationship from the paper: ____

## 4. Step size and capacity
In the code capacity_bits = (n // FRAME) * (HI - LO), which does not depend on DELTA. Check whether the clipping guard changes this: ____

## 5. Dither
Code adds uniform noise in +/-0.5 before rounding to int16. Reason stated in the code comment: ____ . Effect on BER to be measured in T9.

## 6. DCT band choice
Low band perceptible, high band fragile to compression. Source: ____

## 7. Questions E6 must answer
- Smallest DELTA with BER = 0 after the 16-bit WAV round trip on all 6 clips?
- PSNR cost at that DELTA?
- Effect of dither on and off?
- Final choice of DELTA, band and N, and why.

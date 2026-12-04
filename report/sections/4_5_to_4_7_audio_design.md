# 4.5 to 4.7 (Yatharth) - DRAFT. Match headings and equation numbers to the report.
Notation (from report/specs/notation_sheet.md): N = frame size, lo..hi = band limits, step = QIM step, K_perm, C = capacity.
Final values from E6: N ____, band ____ to ____, step ____, dither ____.

## 4.5 DCT framing and band choice
- Samples are split into F = floor(n / N) frames of N samples, orthonormal DCT-II per frame.
- Embedding uses coefficients lo..hi-1 of each frame: (hi - lo) per frame, F * (hi - lo) in total.
- Capacity: C = floor(F * (hi - lo) / 8) bytes. 20 s clip at 44.1 kHz: ____ B (code), checked by scripts/eq_check.py.
- Why mid-band: low band is more audible, high band is more fragile (source ____). Selection evidence: E6 (e6_justification.md).

## 4.6 QIM embedding and extraction
- Coefficient c, step D. v = c / D, q = round(v).
- Embed bit b: keep q if q mod 2 = b, else move to q+1 or q-1, whichever is nearer to v. New value q' * D.
- Extract: b = round(c' / D) mod 2. Blind: no original clip needed.
- Embedding distortion: mean squared shift per embedded coefficient = D^2 / 3 (derived; verify against eq_check_mse.csv: ratio ____).
- Rounding to int16 and dither (uniform +/-0.5) add noise of variance 1/6 (std 0.41) per sample.
- Bit error under additive Gaussian noise of std s on a coefficient: P = 2 Q(D / (2 s)). [compare with report Eq. 4.20: ____ same / different. Recomputed at final step ____ with measured noise ____ from real clips [Y3]]
- Header and body: header coefficients are sequential positions 0..8*header_len-1 (no key); body uses the keyed permutation with header positions removed.

## 4.7 Keyed permutation and capacity budget
- pi = argsort of the AES-128-CTR keystream under K_perm (zero IV), read as uint64 values. Same key gives the same order; a different key gives a different order (test T7).
- Body positions = pi restricted to positions >= 8 * header_len, so the body cannot overwrite the header.
- Capacity budget: header = fixed 11 B + KEM ciphertext (1,088 B for ML-KEM-768); body = IV 16 + ciphertext + MAC 32 for CBC + HMAC. Header plus MAC is ____ % of capacity for a 20 s clip (capacity_table.csv).
- Report text mismatch to fix: Section 4.7 says 51,660 B; the plan says 51,652 B; the code gives 51,660 B raw. Final decision: ____ (explain the difference only if you have found it).

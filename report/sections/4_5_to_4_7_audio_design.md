# 4.5 to 4.7 (Yatharth). Match headings and equation numbers to the report.
Notation (report/specs/notation_sheet.md): N = frame size, lo..hi = band limits, step D, K_perm, C = capacity.
Final values (E6): N 1024, band 32 to 512, step 6.0, dither on.

## 4.5 DCT framing and band choice
- Samples are split into F = floor(n / N) frames of N = 1024 samples; each frame gets an orthonormal DCT-II.
- Embedding uses coefficients lo..hi-1 = 32..511 of each frame: 480 per frame, 480 F in total.
- Capacity: C = floor(F x 480 / 8) bytes. A 20 s clip at 44.1 kHz (882,000 samples, F = 861) gives 51,660 B (code value).
- Why mid-band: low band is more audible and high band is more fragile [TODO: add the source you opened]. Selection evidence: E6 (e6_justification.md); no band or frame sweep result was provided.

## 4.6 QIM embedding and extraction
- Coefficient c, step D. v = c / D, q = round(v).
- Embed bit b: keep q if q mod 2 = b, otherwise move to q+1 or q-1, whichever is nearer to v. New value q' x D.
- Extract: b = round(c' / D) mod 2. Blind: no original clip needed.
- Embedding distortion: mean squared shift per embedded coefficient D^2/3 (derived). Measured/predicted MSE ratio: 1.009 to 1.096 (eq_check_mse.csv).
- Rounding to int16 and dither (uniform +/-0.5) add noise of variance about 1/6 (std 0.41, from the benchmark code comment; not measured here).
- Bit error under additive Gaussian noise of std s on a coefficient: P = 2 Q(D / (2 s)). Check it against the report's Eq. 4.20. The measured sigma from eq420_recompute.csv is 0.0 and is NOT valid (see 6.6); do not use it in Eq. 4.20.
- Header coefficients are sequential positions 0 .. 8 x header_len - 1 (no key); the body uses the keyed permutation with header positions removed.

## 4.7 Keyed permutation and capacity budget
- pi = argsort of the AES-128-CTR keystream under K_perm (zero IV) read as uint64 values. Same key gives the same order; different keys give different orders (T7).
- Body positions = pi restricted to positions >= 8 x header_len, so the body cannot overwrite the header.
- Capacity budget (ML-KEM-768, 20 s clip): capacity 51,660 B; header 11 B fixed fields + 1,088 B ciphertext = 1,099 B (2.13 %); header + 32 B MAC = 1,131 B (2.19 %); free body 50,561 B; largest file 50,511 B (CBC + HMAC) or 50,533 B (GCM) (capacity_table.csv).
- Report mismatch to fix: Section 4.7 and the plan quote different capacities (51,660 B and 51,652 B). The code gives 51,660 B (no length prefix in the audio layer); the team decision on the single figure is pending.

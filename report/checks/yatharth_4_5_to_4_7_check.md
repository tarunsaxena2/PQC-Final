# Cross-check of 4.5 to 4.7 against frozen code (Yatharth, Week 4 Day 2)
Code tag: audio-layer-final | Step ____ | N ____ | band ____ to ____
| Statement in 4.5 to 4.7 | Code (file, function) | Matches (Y/N) | Fix made |
|---|---|---|---|
| Frames F = floor(n/N) | audio_core.py _transform | | |
| Band coefficients lo..hi-1 | LO, HI | | |
| Capacity floor(F*(hi-lo)/8) = ____ B for 20 s | capacity() | | |
| QIM: keep q if parity right, else move toward v | _qim_set | | |
| Extract: round(c/D) mod 2 | _read | | |
| Dither uniform +/-0.5 before rounding | _write | | |
| Permutation: AES-128-CTR zero IV, uint64, argsort | perm_from_key | | |
| Body positions skip header positions | _body_positions | | |
| MSE model D^2/3 (ratio ____ in eq_check) | eq_check_mse.csv | | |
| Eq. 4.20 form and recomputed value ____ | eq420_recompute.csv | | |

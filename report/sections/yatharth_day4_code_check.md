# Statement-vs-code check (Yatharth, Week 3 Day 4)
| Statement in draft | Code location | Matches? (Y/N) | Fix |
|---|---|---|---|
| N = 1024, band 32..512 (or final E6 values) | audio_core.py: FRAME, LO, HI | | |
| Step = ____ | audio_core.py: DELTA | | |
| Capacity = floor(F*(hi-lo)/8) | capacity() | | |
| Parity rule: q mod 2 = bit; else move toward v | _qim_set() | | |
| Extract: round(c/D) mod 2 | _read() | | |
| Dither uniform +/-0.5 before rounding | _write() | | |
| Permutation: AES-128-CTR zero IV, uint64, argsort | perm_from_key() | | |
| Body positions skip header positions | _body_positions() | | |
| Guard raises ClippingError, no output | _write() | | |
| Too large raises PayloadTooLargeError first | check_fits(), embed_all() | | |
| WAV written via temp file and rename | embed_all() | | |
| Eq. 4.20 form matches P = 2Q(D/(2s)) | eq_check_perr.csv | | |
| MSE model D^2/3 matches measurement | eq_check_mse.csv | | |

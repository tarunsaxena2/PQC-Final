# Yatharth's audio work (branch v2-hardening) and how it relates to the tool

Merged into `main` as files: `audio_v2_ref.py`, `audio_ecc.py`, `audio_policy.py`, `docs/v8/`, `results/v2/`, `tools/e*_*.py`, tests `test_v8_4_policy.py`, `test_v8_6_*.py`. `audio_core.py` (tag `audio-layer-final`) is not changed.

## Two audio layers now exist
| | Tool today (`facade_cv2`) | Yatharth's reference layer (`audio_v2_ref.py`) |
|---|---|---|
| Header position | keyed by `header_seed(ek)` (receiver public key) | keyed by K_hdr from the KEM shared secret `ss`, header masked |
| Needs the KEM ciphertext before reading audio | no (key blob is inside the audio) | **yes** (`ss` first), so the ciphertext must travel outside: `--ct-file` always |
| Error correction | optional `--ecc`, own Reed-Solomon RS(255,223), header and body | always on, `reedsolo` RS nsym=16, over the container bytes |
| Sync marker | none | 64-bit key-derived marker, finds start trim up to 511 samples |
| Policy | 50% of capacity, any mono int16 | 30% of capacity, 44.1 kHz 16-bit mono only |
| Frame, step | audio_core (frozen) | N=512, STEP=40 (own DCT + QIM) |
| Used by the CLI / dashboard | yes | **no** |

So the numbers in `results/v2/yatharth_results_v2.xlsx` (E5, E7, E9, E11) describe the **reference layer**, on its own clips. Her/his own workbook says: `layer = reference audio layer (audio_v2_ref.py), NOT the ported real layer`, and every claim row has `old-run flag = YES - reference/synthetic`. They must not be reported as measurements of the tool.

## What was done on the tool side
- Errors of the new layer are mapped to clean messages and exit codes (`facade_cv2.map_audio_error`): `AudioFormatError` and bad audio -> 6, `PolicyError`/`CapacityError` -> 7, `SyncError`/`EccError` -> 6 ("hidden data not found / damaged beyond repair"), `HeaderError` -> 4 (wrong key or no hidden data), `CoverReuseError` -> 2 ("use a different cover"). They are ready, and tested with stand-in exceptions, for the day the ported layer is plugged in. No new CLI flag (no `--allow-reuse`) was added; add it only when `CoverReuseError` is really raised.
- `tools/make_workbook_v2.py` now copies Yatharth's sheets into `final_results_v2.xlsx` as `Y_versions`, `Y_E5_summary`, `Y_E5_trials`, `Y_E7`, `Y_E9`, `Y_E10`, `Y_E11` and lists each in `Run_Info`, marked "REFERENCE audio layer".
- `conftest.py`: if `reedsolo` is not installed the four new test files are skipped with a hint (`pip install -r requirements.txt`); `requirements.txt` had `reedsolo` twice, now once.

## What the team must decide (not decided by Tarun)
1. **Which layer is the final one.** Keeping the tool's layer and describing Yatharth's results as the evaluation of a reference design is consistent only if the report says so. Plugging the reference layer into the tool needs: the KEM shared secret before reading audio (so `--ct-file` always, which removes the key blob from the audio), 44.1 kHz only, the 30% policy, `reedsolo` in the exe, and new capacity and size numbers for Uday's container tables.
2. **Cover reuse** (`CoverReuseError`, `cover_registry.json`): stays in the reference layer unless the tool adopts it.
3. **Unused slots hold random bits**, so distortion and detectability do not fall at low payloads. Leave unused frames untouched, or state it as a limit.

## Things to say plainly in 6.12b (from the results, not from the placeholders)
- E9 (chi-square on the QIM lattice) flagged the stego files **and the covers** (stego 15/15, cover 5/5 in the claims rows): the test does not separate them, and QIM is detectable by design. No stealth claim.
- E7: survives start trim up to 511 samples and noise up to sigma 3; fails end trim, resampling-like changes, scaling x0.9 and MP3 128 kbps.
- E11: no magic bytes, no constant positions in the first 256 bytes (control scanner works). PASS.
- ECC cost (nsym=16): +7.8% at 1 KiB, +6.7% for large payloads; capacity 12,888 B for a 20 s clip.
- The message from Yatharth contains unfilled placeholders (`<PASS/FAIL>`, `<flagged x/y>`, `<from ecc_capacity_cost.txt>`): take the values from the files above. `docs/v8/day4_summary.md` still has `<reference | ported real layer>` and `<real clips | SYNTHETIC>` to fill in; his E11 sheet says "real clips" while the claim rows say "reference/synthetic", so he must confirm which clips were used.

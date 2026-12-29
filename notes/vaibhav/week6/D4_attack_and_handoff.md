# D4: attack review of the tool layer, and hand-off

Script: `tools/v9_redteam_d4.py` (10 checks; run it and keep `results/vaibhav/v9/redteam_d4.txt`).

## Open items found while reviewing the code
| # | Item | Owner |
|---|---|---|
| 1 | Dashboard hides without the receiver key check | Uday |
| 2 | Header position still comes from the public key; wire `stego_key.position_seed` into audio_v2 (F-11) | Yatharth, then Tarun for `--stego-key` |
| 3 | A replayed file is accepted (F-08) | Uday |
| 4 | `--container v1` has no receiver check or pinned sender (legacy warning only) | Tarun |
| 5 | Wrong-stego-key attack cannot be tested until item 2 is done | Vaibhav |

## Tell the team
- v2 `hide` now needs `--receiver-pins` and `--receiver`, and the receiver must run `sign-ek` once.
- Hybrid stego files made earlier (including demo samples) must be made again.
- New passphrases need 12 characters. `auto` no longer falls back to pure-Python.
- I changed other people's files for this: `facade_cv2.py`, `facade_real.py`, `tool_cli_v2.py`, `gui_real.py`,
  `gui_screenshots.py`, `sign_keys_v2.py`, `scripts/v2_flow_check.py` and several tests (Tarun to review).

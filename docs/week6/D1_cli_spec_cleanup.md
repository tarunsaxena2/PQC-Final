# Week 6 (v9), D1: CLI spec and cleanup list

Owner: Tarun Saxena (tool and benchmark layer). Covers F-03, F-15, F-18.
Branch: `v3-security`. Base: `main` at `88f526f`. Status: **draft, needs team sign-off and sir's approval**.

## 1. What the code does today

| Item | Current behaviour in `code/` |
|:--|:--|
| Default container | `tool_cli_v2.py`: `--container` defaults to `v1` |
| Signing | `hide --sign` and `extract --verify` are optional |
| `--container` position | Accepted only before the subcommand |
| Real GUI | `gui_real.py` imports `facade_real` (v1) |
| Tabbed GUI | `gui_tabs.py` imports `facade_mock` |
| Mock mode | `facade_v2_mock` follows the v1 flow |
| Wrong or missing `--ecc` | May end in a generic "not a valid stego file" error |

## 2. CLI rules after the change

1. `--container` defaults to `v2`. v1 runs only with an explicit `--container v1` and prints a legacy warning to stderr.
2. `--container` works before or after the subcommand.
3. v2 `hide` requires `--sign`.
4. v2 `extract` requires `--ek`, `--pin-store` and `--sender`. Signature verification is always on. `--verify` is still accepted and does nothing, so old scripts keep working.
5. v1-only flags (`--sig-out`, `--sig-file`, `--gcm`) are rejected in v2.
6. `--mock` is allowed only with `--container v1`.
7. An existing output file is not overwritten unless `--force` is given (F-14c).

## 3. Error messages and exit codes

Existing exit codes are kept; no new numbers.

| Case | Message | Exit |
|:--|:--|--:|
| v2 hide without `--sign` | `Error: signing is required: pass --sign SENDER.sigsk.enc` | 2 |
| v2 extract without pin | `Error: pass --pin-store pins.json and --sender NAME` | 2 |
| v1-only flag in v2 | `Error: <flag> needs --container v1` | 2 |
| `--mock` without v1 | `Error: --mock needs --container v1` | 2 |
| Output exists | `Error: output file exists: <path> (use --force)` | 2 |
| Unsigned file, wrong sender or name not pinned | existing signature message | 3 |
| v2 header not found | `Error: not a valid stego file, or not made for this receiver key. If it was hidden with --ecc, pass --ecc. For an old v1 file use --container v1.` | 6 |

## 4. Dependencies on other members

| From | Needed | Effect on CLI and GUI |
|:--|:--|:--|
| Vaibhav (F-04) | How the receiver key is verified | New `hide` flags. Proposal: `--receiver-fingerprint`, or a pinned receiver name |
| Vaibhav, Yatharth (F-11) | Stego key file format | Proposal: `--stego-key FILE` on `hide` and `extract` |
| Vaibhav (F-05) | Minimum passphrase 12 | Update both CLI prompts (they say 8) |
| Vaibhav (F-13) | liboqs default | `--backend` default changes |
| Yatharth (F-02) | `load_wav()` by D2 midday | Used wherever the tool reads a WAV |
| Uday (F-08) | Replay errors | Proposed exit 3; message to be agreed |

## 5. D2 impact

- `gui_real.py` moves to `facade_cv2`. It needs new fields: signing key and passphrase (Hide); receiver public key, pin store and sender (Extract).
- `gui_tabs.py` is also imported by `pqc_stego_benchmark.py`, two tools and `test_tool_layer.py`, so those need checking after the facade swap.
- `tests/test_tool_cli_v2.py`, `tests/test_tool_cli_cv2.py`, `tests/test_ecc_rs.py`, `scripts/v2_flow_check.py` and `scripts/release_v2.bat` must be checked against the new defaults.

## 6. Cleanup list (F-15)

Move with `git mv` into `archive/`, so history stays.

**Safe to move now**
- `run_week1.ps1`, `run_week2.bat`, `run_week3.bat`, `run_week3_final.bat`, `run_week4_final.bat`, `run_week5_vaibhav.bat`
- `run_all_v8_day3.ps1`, `run_all_v8_day4.ps1`, `run_all_v8_day5.ps1`, `run_all_for_report.bat` (`tools/build_report_text.py` names the day 4 script in an error message; update it)
- `scratch/`, `dashboard/scratch/`
- `audio/ffmpeg_test/`

**Move after a small fix**
- `START_HERE*.md`: merge what is still true into `README.md`, update `dashboard/README.md`
- `patches/`: update the note at the top of `dashboard/app.py`
- `code/tool_cli_real.py`, `tools/build_exe.bat`: also update `README.md`, `tests/test_tool_cli_real.py`, `tools/test_summary_v2.py`
- `audio/stego_tmp/`: generated files; `git rm --cached` and add to `.gitignore`

**Do not move in this sprint**
- `audio_ecc.py`, `audio_policy.py`, `audio_v2_ref.py`: tests and tools import or use them
- `code/facade_mock.py`, `code/tool_cli.py`: tests still use them
- `run_dashboard.bat`

The reference check was a text search; run the full tests after moving.

## 7. Sign-off

| Member | Approved (date) | Comments |
|:--|:--|:--|
| Vaibhav Gautam | | |
| Yatharth Raghuvanshi | | |
| Uday Pratap Singh | | |
| Tarun Saxena | | |

# Three tool decisions (taken by Tarun, 23 Dec 2026)

These three points concern the shipped tool, which is Tarun's part (tool and benchmark lead). Tarun took the decisions below on 23 Dec 2026 so that nothing waits for another member. They can be changed later by the team; if so, edit this file and `tests/test_capacity_policy.py` together.
The code already follows the recommendation, and `tests/test_capacity_policy.py` fails if someone changes the numbers by accident.

## 1. How is "capacity" defined?
| | Value for the 20 s clip | Where it appears |
|:--|--:|:--|
| Raw capacity (frames x 480 bits / 8) | **51,660 B** | tool (`capacity`, dashboard, CLI), Yatharth's audio layer |
| Old Summary sheet (`cap // 8 - 8`) | 51,652 B | `results/final_results.xlsx`, report Table 6.13 |

**Recommendation:** the raw value, 51,660 B. It is what the real tool computes, needs no hidden constant (nobody could show where the 8 comes from),
and the overhead percentages do not change at one decimal (1,131 B is 2.2 % either way; 1,162 B is 2.25 %).
**If accepted:** in the report write "51,660 B (raw)" and add one line that the older workbook subtracts 8 bytes; no number in the tool changes.
**Decision:** accepted as recommended (Tarun, 23 Dec 2026).

## 2. How much of the clip may be used?
The tool allows at most **50 %** of the raw capacity (`MAX_EMBED_FRACTION = 0.5`, 25,830 B on the 20 s clip). Yatharth's reference layer uses 30 %.
E9 detects the embedding at every payload ratio that was tested, so **neither value is a secrecy guarantee**; the limit only keeps the distortion and the detectability lower.
**Recommendation:** keep 50 % for the shipped tool, call it a policy value (not a security claim) in the report, and keep Yatharth's 30 % as the
"reference" setting in the design study. Changing it is one constant in `code/audio_layer/audio_v2.py` plus the numbers in `capacity_v2.md`.
**Decision:** accepted as recommended (Tarun, 23 Dec 2026).

## 3. Does the tool adopt the reference audio layer?
The shipped tool uses `code/audio_layer/audio_v2.py` (keyed header position, 50 % limit, optional Reed-Solomon `--ecc`).
Yatharth's `audio_v2_ref.py` (30 % policy, 44.1 kHz only, sync marker, `reedsolo` nsym=16) is a design study.
**Recommendation:** do **not** adopt it before the tag. The tool, the exe and every tool-layer result (`results/v2_tool`) are built on `audio_v2.py`,
and switching would invalidate them. In the report and the viva, call the reference layer "a design study that explores a sync marker and a
smaller embed fraction", and never quote its numbers (`results/v2`, sheets `Y_*`) as tool numbers. The dashboard Results page already keeps the two apart.
**Decision:** accepted as recommended (Tarun, 23 Dec 2026).

## Optional extra measurement
`scripts\sign_timing.py` times ML-DSA-65 key generation, signing and verification (the part E8 leaves out because its signature field is a stand-in).
Run it once in the booked window on the DELL laptop (`python scripts\sign_timing.py --n 200`) and add the CSV in `results\v2\` to the report if the
signing cost is discussed. Numbers from any other computer are not headline numbers.

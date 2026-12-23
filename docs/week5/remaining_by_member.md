# What is left, per member (state on 23 Dec 2026)

Rule: a box is ticked only by the person who owns it. Timing and experiment results must come from the booked window on the project machine; do not copy numbers from another computer. The live check is `python scripts\readiness_v2.py`.

## Done (all members)
- Facade and command line v2 (`facade_cv2.py`, `tool_cli_v2.py`), container v2, key layer v2, tool audio layer `audio_v2.py` with optional `--ecc`.
- D1 sign-off boxes for all four members and sir's approval (`docs/week5/d1_signoff.md`).
- D3 timing window on the DELL laptop (E2 x3, E8 container v2 x3), D4 workbook `results/v2/final_results_v2.xlsx` and claims register v2.
- D5 README, limitations, executable `dist\pqc_stego_v2.exe` (built 22 Dec; `scripts\v2_flow_check.py` 14 of 14 on the exe).
- Final dashboard (`dashboard/stego_app.py`): Overview, System, Hide (full tool and key trace, with a choice of liboqs, OpenSSL or pure Python), Decrypt and measure, Compare 3 audios, Results, Status and docs.
- Tests: over 640 passing on the DELL laptop and on the Linux check machine.

## Open before the final tag
1. **T15 clean-install log** (`results/vaibhav/t15_v2_log.txt`, the name must contain `v2`). Owner: Vaibhav. Steps: `docs/week5/t15_instructions_for_vaibhav.md`.
2. **Final tag `v2-hardening-final`** (Tarun, `scripts\release_v2.bat`) once the readiness table shows only the tag open. Never move tag `audio-layer-final` or the v7 submission.

## Decisions the team still has to take
The three tool decisions (capacity figure, embed limit, reference audio layer) are written up with a recommendation in `docs/week5/decisions_open.md`; the owner only has to confirm in chat.
- **Capacity figure:** 51,660 B (raw, what the tool computes) or 51,652 B (what the old Summary sheet stores). See `docs/capacity_decision.md`; Yatharth owns the audio layer.
- **Claims register v2:** 25 rows still rest on runs made before Week 5, 17 need a value re-check, 9 refer to a sheet that is not in the v2 workbook, 4 are new v2 claims (authentication, no magic, ECC, low payload). None of these numbers may go into the report unchecked.
- **Timing caveats to state in the report:** the E2 pipeline timing still uses container v1; the E8 container v2 timing excludes signing time.
- **Report:** the v7 PDF (14 Dec) predates Week 5. Drafts for the new text are in `docs/week5/report_text_tool_layer_DRAFT.md` and the section 6.12b/6.12c drafts; they are not merged into the report.

## Per member
- **Vaibhav (key layer):** T15 log (above).
- **Yatharth (audio layer):** fill the placeholders in `yatharth_audio_status.md`, say which clips E11 used, and confirm the capacity figure. His reference layer (`audio_v2_ref.py`) is a design study and is not shipped; its numbers must not be reported as tool numbers.
- **Uday (container):** nothing open on the code; review the report drafts for the container sections.
- **Tarun (tool and benchmark):** tag after T15, and merge the report text when the team decides to update the report.

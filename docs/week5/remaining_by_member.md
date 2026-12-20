# What is left, per member (state after the final package, 19 Dec 2026)

Rule: a box is ticked only by the person who owns it. Timing and experiment results must come from the booked window on the project machine; do not copy numbers from another computer.

## Tarun (tool and benchmark)
Done in the repo: facade and CLI v2 on Uday's glue and Vaibhav's key layer, keygen default hybrid, `--plain`, `--ecc`, dashboard (Overview, Hide, Decrypt and measure, Compare 3 audios), readiness script, sir's Q&A (`sir_qa.md`), viva rows.
Still to do on his machine:
1. Install liboqs on Windows (cmake + Visual Studio Build Tools, then `python -c "import oqs; print(oqs.oqs_version())"`). Without it the tests skip 60+ cases and timings are not headline results.
2. `python -m pytest tests -q` in the venv: expect 2 to 7 skipped, not 70.
3. After the code freeze: `python tools\v2_timing_window.py` (3 or more repeats, raw files kept in `results\v2\raw`), then `python tools\make_workbook_v2.py` and `python scripts\claims_v2.py`.
4. `tools\build_exe_v2.bat`, then the v2 round trip with the exe (keygen, sign-keygen, hide --sign, pin-add, extract --verify).
5. Tick D1 (own box), get sir's approval, `python scripts\readiness_v2.py` until only the tag is open, then `scripts\release_v2.bat`.

## Vaibhav (key layer)
Done: key layer v2 (`keys_v2`, `session_v2`, `sender_auth`), claims rows v8, byte tables, tests, E1 v2 rerun.
To do: tick his D1 box; run T15 clean install on a clean Windows user with a log whose name or folder contains `v2` (`docs/week5/t15_instructions_for_vaibhav.md`); answer Tarun: `k_hdr` is not used (header seed comes from the public key), `k_sync` is waiting for the sync marker; confirm the timing window.

## Yatharth (audio layer)
Pushed on `v2-hardening` (20 Dec): reference layer (keyed header, sync marker, Reed-Solomon), policy, E5/E7/E9/E11 results, 6.12b draft, tests. See `docs/week5/yatharth_audio_status.md`.
To do: fill the placeholders (day4_summary, message values), say which clips were used (E11 says real, the claims rows say synthetic), decide with the team whether the tool adopts his layer (it does not today), confirm the policy value after E9, E10 (only if time), 6.12b wording (E9 flags covers too: no stealth claim), tick his D1 box. The tool has its own `audio_v2.py` + optional `--ecc` in the meantime.

## Uday (container and integrity)
Done: container v2 (`container_v2.py`), glue (`container_v2_glue.py`) with contract tests, results workbook, abstract drafts, D1 box ticked on his branch.
To do: tick the D1 box in `docs/week5/d1_signoff.md` on `main` (it is not ticked there); keep the `backend=` option that Tarun added to `seal`, `receiver_candidates` and `open_container`; review `notes/week5/container_v2_spec.md` against the stored lengths with `--ecc` (stored = coded_len).

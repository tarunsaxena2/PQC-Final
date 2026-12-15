# Week 5 (v8) - Tarun task map: what is done here and what still needs a person
Branch `v2-hardening` only. Tag `audio-layer-final` and the v7 submission stay untouched. Sir's approval needed before starting.

| Task | Deliverable | State in this package | Still to do (who) |
|---|---|---|---|
| D1 | Facade and CLI v2 spec | `docs/week5/facade_v2_spec.md` written, all flags / exit codes / messages | sign-off by all four, then freeze |
| D2 | Facade + CLI v2 on mocks, then real | `facade_v2_mock.py`, `facade_v2.py`, `tool_cli_v2.py`; 29 tests run on mock AND real; error cases tested | swap to container v2 / audio v2 when Uday / Yatharth deliver; run tests on Windows |
| D3 | E2 and E8 in booked window, median, raw saved | `tools/v2_timing_window.py` (preflight, repeats, median, raw kept) + checklist | Tarun runs it on Windows in a booked window |
| D4 | final_results_v2.xlsx, claim rows, old-run flags | `tools/make_workbook_v2.py`, `scripts/claims_v2.py` (42 of 55 current claims flagged pre-v2, 4 new open rows) | needs the real D3 output and E-results from teammates; fill N-01..N-04 values |
| D5 | exe, README + limitations, T15, freeze, tag | `tools/build_exe_v2.bat`, `docs/week5/limitations_v2.md`, `scripts/release_v2.bat`, T15 instructions | build exe on Windows, Vaibhav runs T15, README edit, tag `v2-hardening-final` |

Tests tracker: T15 (Tarun / Vaibhav, D5), E2 / E8 (Tarun, D3).

# Tarun: remaining work pack

Copy the folders of this zip into the project root (it overwrites only `scripts\release_v2.bat`), then:

    venv\Scripts\activate
    python -m pytest tests\test_readiness_v2.py -q
    python scripts\readiness_v2.py

The table shows what is DONE and OPEN. Work through the OPEN lines in the order of `docs\week5\final_run_order.md`.

| File | Use |
|---|---|
| scripts\readiness_v2.py | Status table; `--strict` is used by release_v2.bat |
| scripts\release_v2.bat | Final tag, now checks branch `main` |
| docs\week5\d1_signoff.md | Tick boxes of all four + sir |
| docs\week5\sir_approval_request.md | Message to sir |
| docs\week5\final_run_order.md | Exact commands after freeze (D3 to tag) |
| docs\week4\mock_presentation_runbook.md | Timing and checklist for the mock |
| docs\week4\team_requests.md | What to ask Vaibhav, Yatharth, Uday |

Not possible from here (you must do): the booked-window timing run, recording the backup video, the rehearsal, submission, sir's approval.

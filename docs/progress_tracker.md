> **Archived.** This table is the Week 1 to 4 plan as it stood in December. The status words below are not maintained any more. Current state: run `python scripts\readiness_v2.py` and read `docs/week5/remaining_by_member.md`.

# Progress tracker: Tarun's 20 tasks (plan v7)

Status words: PUSHED = in your branch. READY = files made, you must run, check and commit. BLOCKED = needs others. TODO = not started.

| Wk | Day | Task | Status |
|---|---|---|---|
| 1 | 1 | Folder, status sheet, issue log, GUI and CLI run, versions | PUSHED (screenshot files: run the capture tool) |
| 1 | 2 | Facade spec, mock facade, code-gap and Linux lists | PUSHED (spec needs agreement of all four) |
| 1 | 3 | Workbook inventory, benchmark plan, timing machine | READY (docs\week1) |
| 1 | 4 | Refs 28 to 36, claim check, QKD note part D | PARTLY DONE: refs 28 to 36 checked on source pages (docs\week1\day4), your own opened_on dates, report sentences, library requests, QKD parts A to C and the merge are open |
| 1 | 5 | Talk, metric list, section map | READY |
| 2 | 1 | Four-tab GUI | READY (docs\week2) |
| 2 | 2 | CLI subcommands, harness skeleton | READY (docs\week2) |
| 2 | 3 | Excel, JSON, T13, psutil columns, PowerShell examples | READY (docs\week2) |
| 2 | 4 | Integration day | BLOCKED on Vaibhav, Yatharth, Uday modules |
| 2 | 5 | Ring review, T12, README draft, refs 28 to 36 download | README liboqs build block written (confirm with Vaibhav), download tracker filled with links; the review, T12 run and downloads are yours |
| 3 | 1 | Style guide, Chapter 6 skeleton, claims-register template, timing schedule | TODO |
| 3 | 2 | Run E2 in the booked window | TODO, needs liboqs and the frozen machine |
| 3 | 3 | Honest comparison table, 6.12d | TODO, needs E1 and E2 data |
| 3 | 4 | Draft 3.1, 3.2, 3.6, 3.7, 5.1, 5.7, 5.8, appendices, QKD note placed | TODO |
| 3 | 5 | final_results.xlsx, frozen repo, draft 6.2 to 6.5 and 6.11, claims register check | TODO |
| 4 | 1 | Finalise chapters, redraw figures 3.1 and 3.5, GUI screenshot figure | TODO |
| 4 | 2 | Finalise 6.2 to 6.5, 6.11, 6.12d, Ch. 7, appendices, merge, send draft | TODO |
| 4 | 3 | Re-run affected benchmarks, pinned requirements, final README | TODO |
| 4 | 4 | Package, PyInstaller .exe, demo video, slides, DOCX and PDF export | TODO |
| 4 | 5 | Rehearse, final checklist, submit, mock presentation | TODO |

Count: 2 pushed, 7 ready (W1 D4 now partly done), 1 blocked, 10 not started. See docs\remaining_work_week1_week2.md for what is left.
Things outside your control: liboqs-python build (Vaibhav), the other layers, the booked timing windows, sir's answers on deadline and deliverables.

## Facade interface v2 (done after Vaibhav's reply)
Mock facade, CLI, GUI tabs, e2e check, tests, screenshot tool and T12 smoke test now use passphrase, backend, level mapping, zeroise and the backend banner. See docs\facade_interface_v2.md. READY (apply and test on your laptop).

## Team status (from the messages you received)
| Who | Status |
|---|---|
| Vaibhav | says (second message) that the key layer, hybrid, BB84-sim, ML-DSA demo and the E1/E4 runners are pushed on dev-vaibhav, 221 passed after merging main (not verified by me). Proposes Mon 7 Dec E1, Tue 8 Dec morning E4, Tue afternoon E2 on his laptop with you sending the command. Waits for: your confirmation, the v2 script on origin, the capacity decision |
| Yatharth | needs the official script on main, the issue log link, the .bib question and the status sheet link answered. His audio branch is not on GitHub yet |
| Uday | not contacted. The hybrid-x25519 header decision (+32 bytes or a separate file) is his and still open |

## Open decisions
1. hybrid-x25519 header: option A (+32 B, my vote) or B (separate file). Uday decides.
2. How you run E2 on Vaibhav's machine (side by side or remote).
3. Whether the optional qkd_key_file and out arguments are accepted by all four.
4. Which capacity figure is the usable one (51,660 or 51,652 B). Yatharth decides.

## Added after Vaibhav's second message
- tool_cli.py no longer prompts when PQC_STEGO_NO_PROMPT=1 or stdin is not a terminal (getpass ignores stdin on Windows). Tests use that.
- tools\merge_results.py (per-experiment JSON to one workbook and one JSON) and tools\check_repo_hygiene.py (BOM and conflict markers). READY, tested in the sandbox only.
- Workbook columns added: KeyExchange qubits, sessions, bb84_ms; QBER_Sweep time_std_ms, trials.
- docs\e2_command_for_vaibhav.md and docs\capacity_decision.md.
- Open: capacity decision, push of v2 to origin before Tue 8 Dec, whether Tue afternoon works for you, integration day (needs Yatharth's and Uday's modules on origin).

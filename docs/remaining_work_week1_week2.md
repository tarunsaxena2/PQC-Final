# What is left in Week 1 and Week 2 (Tarun), status 2026-12-08

## Urgent (Tuesday 8 Dec)
- E2 timing window on Vaibhav's laptop (afternoon). Before it: push v2 script to origin, same SHA256 on both machines (Get-FileHash), reply to Vaibhav (docs\team_messages.md).
- Capacity decision 51,660 B or 51,652 B (Yatharth decides, docs\capacity_decision.md).

## Week 1
- Day 1: run capture_gui_shots.py on your Windows laptop (6 PNG in results\gui_shots), commit.
- Day 2: get all four members to agree the facade spec, including the optional qkd_key_file and out arguments.
- Day 3: all four run collect_machine_spec.py, choose the timing machine; run add_issues.py after pulling main; confirm the workbook inventory on your own xlsx.
- Day 4: open each source of refs 28 to 36 and write your opened_on date; paste the report sentences that cite [28] to [36] into claim_check_T13.md; send library requests (28, 29, 30, 32); add references_PQC_add_35_36.bib to references_PQC.bib; fix reference 36 authors and the Iceberg Quantum affiliation of 35 (see claim_check_T13.md); QKD note part D access date, intro and closing; merge A to D when Vaibhav, Yatharth and Uday send A, B, C.
- Day 5: give the talk and get agreement on metric list, issue-log columns, v7 section map.

## Week 2
- Day 1 and 2: run the four-tab GUI and the harness (--isolate) on Windows; run smoke_t12_gui.py (T12).
- Day 3: run pytest on Windows; check proc_delta_mib is filled; run run_all.ps1 in PowerShell once (never tested).
- Day 4 (blocked): write facade_real.py; needs Vaibhav, Yatharth and Uday modules on origin; Uday decides the hybrid-x25519 header (+32 B or separate file); log bugs by module.
- Day 5: ring review of Vaibhav's key layer (checklist is empty; needs his code); T12 result; confirm README liboqs block with Vaibhav and fill the passphrase prompt TODO; download refs 28 to 36 (need 7 of 9, now 5 of 9 are open access).

## Waiting on others
Vaibhav: code, liboqs steps, QKD part A. Yatharth: audio module, capacity decision, QKD part B. Uday: container, header decision, QKD part C.

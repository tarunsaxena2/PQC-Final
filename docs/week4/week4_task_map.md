# Week 4: every task of Tarun, where its file is and what is left

Status words: Made = a file exists in this zip and was checked as stated; Needs you = a human step the file cannot do; Not possible here = cannot be produced by a script.

| Day | Task (roadmap v7) | File(s) | Status |
|---|---|---|---|
| D1 | Finalise Ch. 3.1, 3.2, 3.6, 3.7, 5.1, 5.7, 5.8 from the frozen workbook | drafts already on branch tarun-w3-clean (report\sections\) | Made earlier; numbers re-checked by scripts\verify_claims.py (51 of 51 pass). Needs you: read them, confirm the titles against the college format |
| D1 | Figure 3.1 workflow, Figure 3.5 architecture (header, mode byte, MAC) | report\figures\fig_3_1_workflow.png/.svg, fig_3_5_architecture.png/.svg; scripts\make_figures.py | Made (viewed). Rebuild after any design change |
| D1 | GUI screenshot figure (T12) | report\figures\gui_four_tabs.png and four single tabs (taken on Windows, from dev-vaibhav) | Made. Needs you: retake if the GUI changes |
| D1 | Stretch: results dashboard, --dashboard command | dashboard\app.py, .streamlit\config.toml, requirements_dashboard.txt, patches\0001 and 0002 | Made. Tested with Streamlit AppTest on Linux (streamlit 1.68, no exception for 4 schemes); the patches apply with git apply and parse. Needs you: run on Windows; check streamlit and plotly wheels for Python 3.14 |
| D2 | Finalise 6.2 to 6.5, 6.11, 6.12d | report\sections\6_11_discussion.md, 6_12d_deployment_limits.md (overhead corrected to the E8 figure: 1,163 B, 2.25%) | Made. 6.2 to 6.5 unchanged (on tarun-w3-clean) |
| D2 | Ch. 7, rewrite 7.2 and 7.3 so done items are gone (T7) | report\sections\7_conclusion_future_work.md (with a table of done items) | Made as a draft. Needs you: the old 7.2 and 7.3 are not in the repository; delete every item that is in the table of section 7.4 from the old lists |
| D2 | Appendix A (PowerShell, liboqs steps), Appendix B (E5 to E9) | report\appendices\appendix_A_commands_powershell_FINAL.md, appendix_B_workbook_map_FINAL.md (from scripts\make_appendix_b.py) | Made |
| D2 | Merge all sections, TOC, references | scripts\merge_report.py; report\export\report_full_draft.md, MISSING.md, report_full_draft_DRAFT.docx and .pdf (20 pages) | Made: 23 of 39 sections found, 16 missing (list in MISSING.md). Several found sections are still templates with ____ blanks (2.1, 2.5 and others). Not the college format. References "all 36 cited": not checkable until the text is complete |
| D2 | No claims-register row open | report\claims\claims_register_tarun_rows_with_cells.csv (51 rows, all pass) | Tarun's rows done. Yatharth's 16 and Uday's 4 rows still have blanks; merge the four files after they fix them |
| D2 | Send the full draft to the supervisor | docs\week4\supervisor_email_draft.md | Needs you |
| D3 | Re-run affected benchmarks, update workbook, JSON, claims, every place | scripts\run_e2_my_laptop.bat (earlier zip), tools\harness.py --merge, scripts\verify_claims.py | Needs you, only if something changes |
| D3 | Freeze requirements.txt | requirements.txt (pinned, from the results machine) + requirements_dashboard.txt | Made |
| D3 | Final README in PowerShell | docs\week4\README_FINAL_WINDOWS_POWERSHELL.md | Made; commands not run on Windows. Vaibhav tests it on D4 (T15) |
| D4 | Package results, logs, tool; PyInstaller .exe on a clean account | scripts\package_release.bat, scripts\build_exe.bat (from dev-vaibhav) | Made, NOT run on Windows. Needs you: run, test the .exe on a clean account |
| D4 | Backup demo video | docs\week4\demo_script_and_video_plan.md | Script only. Not possible here: you record it |
| D4 | Slides: your 3 to 4, merged deck 12 to 15 with speaker notes | slides\week4\PQC_Stego_deck.pptx (14 slides, notes on every slide, validated, viewed); scripts\make_deck.js | Made. Slides 5 to 7 are placeholders for Vaibhav, Yatharth, Uday |
| D4 | Export report to DOCX and PDF, check captions, audit, references | docs\week4\export_and_audit_checklist.md | Checklist; drafts exported (see D2) |
| D5 | Rehearse demo, benchmark walkthrough, why key exchange is a small share | docs\week4\viva_qa.md, demo_script_and_video_plan.md | Made. Needs you: rehearse |
| D5 | Final checklist, submit, mock presentation, limitations note | docs\week4\final_package_checklist.md, limitations_note.md | Made; submit and mock presentation need you |
| (also) | Abstract numbers | scripts\fill_abstract.py; report\export\abstract_filled_DRAFT.txt | Proposal for Uday; [TAMPER_RESULT] left open (E8 and T6 data) |

# Things to settle before the numbers freeze (found while reading the repo)

| # | Finding | Where | What to do |
|---|---|---|---|
| 1 | Vaibhav's Week 3 and 4 work (final_results.xlsx, facade_real, tool_cli_real, GUI, tables) is on branch dev-vaibhav and is NOT merged into main | git branches | Merge via pull request; then freeze and tag |
| 2 | main README.md contains committed merge-conflict markers (<<<<<<< HEAD) | main | Fix README, run tools\check_repo_hygiene.py |
| 3 | B_QKD figures disagree: E1 648.9 B, E4 about 2,191 B at 0% QBER, old report about 739 B, README about 946 B | E1, E4, Eq. 6.2 | Define B_QKD once (what is counted), use one figure in abstract and 6.5 |
| 4 | Capacity: 51,660 B (code, final_numbers.md) vs 51,652 B (plan, Excel Summary) | Y2 task | One figure everywhere; capacity_decision.md is on main |
| 5 | Versions differ: results Summary has Python 3.14.5, cryptography 50.0.2; final_numbers.md lists Python 3.14.10, cryptography 51.0.0 | Summary vs final_numbers.md | Use the results machine's list in Table 4.2 |
| 6 | machine_spec says power plan Balanced and on battery; E1, E2 meta say High performance | results\vaibhav | Ask Vaibhav; run check_noise.py; state the truth in 6.2 |
| 7 | E1 and E2 ran 14 s apart in one harness run on Tue 8 Dec, not in separate booked windows; E2 was run by Vaibhav | JSON timestamps | Write it as it happened (see timing_window_schedule.md) |
| 8 | README uses Command Prompt (activate.bat); plan v7 says PowerShell only | README | Use Appendix A commands |
| 9 | E3 has no workbook sheet; --dashboard (Stretch) not present | workbook | Ask Uday; dashboard stays optional |
| 10 | QKD note part B empty, part C missing, no sourced deployment-time figure | notes | Chase Yatharth and Uday; no invented figures |
| 11 | Ref [28] is an image survey cited for audio claims | claim_check_T13.md | Open the audio review, confirm title and authors, add as [37] or reword |
| 12 | liboqs rows make a new context per call | E1 | Say in 6.3 (done in the draft) |

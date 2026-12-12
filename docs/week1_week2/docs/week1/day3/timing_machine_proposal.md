# Timing machine proposal (Week 1 Day 3)

Plan v7: E1, E2 and E4 run only on one frozen Windows machine in booked, non-overlapping windows:
Monday E1 (Vaibhav), Tuesday morning E4 (Vaibhav), Tuesday afternoon E2 (Tarun). Quality experiments run on each member's own machine.

## Decision rule
Pick the machine that is quiet, has the most cores and RAM, can stay on mains power, and where Defender scans and Windows Update can be paused for the window. The choice is made after all four machines are compared. Nothing below is decided yet.

## Step 1: each member runs (venv active, repo root)
    python docs\week1_week2\tools\collect_machine_spec.py
and pastes the table in the shared sheet.

## Step 2: comparison table (fill in)
| Item | Vaibhav | Yatharth | Uday | Tarun |
|---|---|---|---|---|
| Windows version and build | | | | 10.0.19045 (from versions_day1.json) |
| CPU | | | | |
| Cores (physical / logical) | | | | git reported up to 4 threads |
| RAM (GiB) | | | | |
| Python | | | | 3.14.0 |
| liboqs-python imports | | | | not installed yet |
| Can pause Defender/Update, stay on mains | | | | |

## Step 3: freeze checklist (Week 3 Day 1, manual)
- [ ] Windows High performance power plan on
- [ ] Other apps closed
- [ ] Windows Update paused, Defender scans paused for the window
- [ ] 3-trial dry run done
- [ ] Python, liboqs, numpy, scipy, cryptography, psutil versions recorded
- [ ] Machine spec JSON saved with the results

## Proposal
Proposed machine: TO BE FILLED after Step 2. Reason: TO BE FILLED.

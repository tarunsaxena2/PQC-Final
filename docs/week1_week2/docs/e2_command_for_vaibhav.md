# E2 timing run on Vaibhav's laptop (Tuesday 8 Dec afternoon)

Vaibhav runs the command and sends back the JSON, so nobody needs remote access. Nobody else runs a timing job in that window.

## Before the window
1. v2 of code\pqc_stego_benchmark.py must be on origin and the same on both machines. Compare the hash on both:
       Get-FileHash code\pqc_stego_benchmark.py -Algorithm SHA256
2. liboqs must be the back-end that is used. Check at the top of the Summary sheet after the dry run: liboqs = True, and in the Pipeline sheet the backend column of the PQC and Hybrid rows says liboqs.
3. Dry run (a minute or two, no timing value):
       python code\pqc_stego_benchmark.py --cli --quick --isolate --only E2 --out results\e2_dry.xlsx --json results\e2_dry.json
4. Machine freeze checklist (docs\week1\day3\timing_machine_proposal.md): High performance power plan, other apps closed, Windows Update and Defender scans paused, venv with Python 3.14 and the pinned packages.

## The run (one fresh python process per scheme: QKD, PQC-768, PQC-1024, Hybrid)
    python code\pqc_stego_benchmark.py --cli --isolate --only E2 --backend auto --pipe-trials 30 --warmups 3 --out results\e2_<machine>_<yyyymmdd>.xlsx --json results\e2_<machine>_<yyyymmdd>.json
    python docs\week1_week2\tools\collect_machine_spec.py

Send back: the JSON, the xlsx and results\machine_spec_<COMPUTERNAME>.json.
Defaults used: 20 s synthetic carrier, payloads 1, 4, 8, 16, 32 KiB, 30 trials per row, 3 warm-ups. --backend auto takes liboqs first.
On Windows the memory columns (proc_peak_mib, proc_delta_mib) should be filled. If they are empty, tell Tarun before the numbers are used.

## After
python docs\week1_week2\tools\merge_results.py results\final_results.xlsx results\final_results.json results\e1_*.json results\e2_*.json results\e4_*.json
(The final merge is a Week 3 Day 5 task. Run it early on the real files to find problems.)
Nothing from the dry run goes into the report.

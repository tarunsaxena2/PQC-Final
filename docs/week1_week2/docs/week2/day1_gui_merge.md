# Week 2 Day 1: GUI with four tabs (Benchmark, Keygen, Hide, Extract)

What changed (code\pqc_stego_benchmark.py and code\gui_tabs.py):
- run_gui() now has one top-level notebook. The old Benchmark window (configuration, progress bar, Log / Results / Plots) is the first tab, unchanged. gui_tabs.build_tabs(root, notebook=main_nb) adds Keygen, Hide, Extract.
- Hide tab: mode selector (pqc, hybrid-x25519, hybrid-qkdsim). The QKD key file field is enabled only for hybrid-qkdsim and is labelled simulation.
- Errors are shown in plain language on the tab (wrong key, payload too big, missing QKD key file), no pop-ups.
- GUI defaults now 30 KEM trials and 30 pipeline trials (plan needs 30 plus). Excel path uses pathlib.
- The tabs still use facade_mock. Integration day: change one import line in gui_tabs.py.

Check it (cmd, venv active):
    python code\pqc_stego_benchmark.py
You should see four tabs. Then the automatic smoke test (T12), do not touch the mouse while it runs:
    python docs\week1_week2\tools\smoke_t12_gui.py
    type results\t12_gui_smoke.txt
Screenshots for the report (also saves 04 to 06):
    python docs\week1_week2\tools\capture_gui_shots.py benchmark
    python docs\week1_week2\tools\capture_gui_shots.py tabs
Tested in a Linux sandbox with a virtual display, not yet on Windows.

# 10-minute talk: tool and benchmark plan (Week 1 Day 5, Tarun)

Goal of the talk: get all four members to agree three things: the metric list, the issue-log columns, the v7 section map. Present only facts that exist today.

| Min | Slide | What to say |
|---|---|---|
| 0:00 | My layer | Tool and benchmark layer: hide/extract facade, CLI, GUI, benchmark harness, Excel/JSON export, packaging, README |
| 1:00 | What exists today | The script runs on Windows with Python 3.14: --selftest and --cli --quick exit 0. It has E1 to E4, a GUI with the Benchmark tab, Excel and JSON export. ML-KEM back-end today is cryptography/OpenSSL; liboqs is not installed yet |
| 2:00 | Gaps | Show code_gap_list.md: no --only/--backend/--mode, no hide/extract, no E5 to E9, memory by tracemalloc only, trial defaults too low |
| 3:30 | Facade and modes | hide(carrier, file, ek, level, mode) and extract(stego, dk). Modes pqc, hybrid-x25519, hybrid-qkdsim, mode byte in header. Ask: agree the optional qkd_key_file and out arguments. Mock facade, CLI and GUI tabs already run on the mock |
| 5:00 | Scope tiers | Core E1, E2, E4, E8, QKD note, honest comparison. Extras E3, E5 to E7, E9. Cut order E9, E7, then E5/E6 depth |
| 6:00 | E2 and memory | Four schemes at 1/4/8/16/32 KiB, rho = T_kx / T_total, wire %, psutil peak_wset plus idle baseline and delta |
| 7:30 | Honest comparison | PQC sends more bytes (2,272 B against the BB84 classical bytes); the argument is no quantum hardware, no distance limit, software deployment. BB84 byte figure must be defined: quick run about 946 B, old report about 739 B |
| 8:30 | Windows rules and timing | Windows 10/11 only, Python 3.14, fresh python.exe per experiment, booked timing windows. Timing machine chosen after all four run collect_machine_spec.py |
| 9:15 | Decisions needed | Metric list, issue-log columns, v7 section map, qkd_key_file/out arguments |

## Do not say
- Do not quote any quick-run timing as a result (3-trial smoke test).
- Do not call the BB84 code quantum security. It is a classical simulation.
- Do not say liboqs works until Vaibhav shows the enabled-KEM list.

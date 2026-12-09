# Vaibhav Week 3 checklist (plan v7). Technical items only; report writing is parked.

| Day | Plan task | Output | Command | Status |
|---|---|---|---|---|
| 1 | Freeze timing machine, 3-trial dry run, run E1 in the booked window | machine spec sheet, dry-run log, raw E1 JSON, byte table | `run_week3.bat spec`, `run_week3.bat dry`, `run_week3.bat e1` | Code + tests ready. The real run needs the quiet machine |
| 2 | Run E4 (Tuesday morning window) | raw E4 JSON | `run_week3.bat e4` | Code + tests ready |
| 3 | ML-DSA demo: sign ek, verify, substituted ek rejected | demo log | `run_week3.bat mldsa` | Done and tested here |
| 4 | Drafting chapters | parked (notes) | | Parked |
| 5 | Save results sheet, tag key-layer code | JSON in results/vaibhav, git tag | see below | Yours |

## Before the real E1 / E4 run (manual, `tools/machine_spec.py` prints this too)
Charger plugged in; Windows power plan High performance; close all other apps; pause Windows Update; turn Defender real-time protection off for the window (back on afterwards); do not use the laptop during the run. E2 (Tarun) must not run at the same time.
The run refuses to start if the pre-flight check finds a problem (power plan, battery, busy CPU). `--force` overrides, but then the numbers are not report-grade.

## What the JSON contains
Tarun's format: `meta` + `kex` rows (E1) and `qber` rows (E4). Extra rows and keys beyond his file: X25519+ML-KEM-768 per back-end, a `Hybrid(ML-KEM-768+BB84-sim)` row, `b_qkd_bytes`, `qubits`, `sessions`, `bb84_ms`, E4 `time_std_ms`, E4 points 0 and 13 percent in addition to his eight. Backend names: liboqs, openssl, pure, simulation. `sk_bytes` is the FIPS 203 dk size for every back-end.
Memory: `proc_baseline_mib` is the process peak right after imports, `proc_peak_mib` after the timed trials, `proc_delta_mib` the difference (null where the OS has no peak_wset); `peak_mem_kib` is tracemalloc.

## Day 5: save and tag
```
git add results/vaibhav notes/vaibhav/week3
git commit -m "key-layer: Week 3 E1, E4, ML-DSA results"
git tag week3-key-layer
git push
git push origin week3-key-layer
```

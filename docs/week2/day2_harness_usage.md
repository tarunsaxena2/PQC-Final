# Week 2 Day 2: CLI subcommands and harness skeleton

## CLI subcommands (done earlier, code\tool_cli.py, mock facade)
keygen, hide, extract with --mode pqc | hybrid-x25519 | hybrid-qkdsim.

## Harness flags (code\pqc_stego_benchmark.py)
| Flag | Meaning |
|---|---|
| --only E1,E2,E4 | run only these experiments. E5 to E9 are accepted but reported as skipped (not implemented). Unknown names are rejected (exit 2) |
| --backend auto / liboqs / openssl / pure / simulation | which ML-KEM back-end to use. simulation = BB84-sim only. Results carry the back-end in the backend column |
| --isolate | runs each experiment in a fresh python.exe (subprocess): E1 per back-end and level, E2 per scheme, E3, E4. Each process records an idle baseline first, results are merged into one workbook |
| --warmups N | warm-up runs before timing (default 3, plan) |
| --qber-trials N | trials per QBER point in E4 (default 30, plan) |
| --skip-pure | skip pure-Python ML-KEM |
Existing flags still work: --cli --quick --selftest --trials --pipe-trials --audio --out --json.

## How the memory columns work (V7-6)
- proc_baseline_mib: working set just before the experiment starts. proc_peak_mib: psutil peak_wset after it. proc_delta_mib: peak minus baseline.
- Only Windows has peak_wset. On other systems the columns show rss and the delta stays empty on purpose.
- Trust the delta only when mem_mode is isolated (fresh process). In-process runs share one high-water mark, so the delta is a rough value.
- The peak of a fresh process can include start-up transients (imports). Report the raw peak and the baseline next to the delta.
- tracemalloc columns are kept. liboqs C memory is visible only in the process-level figure.

## Windows spawn rule
No multiprocessing is used. The runner uses subprocess with a worker mode (hidden flags --worker-cfg, --worker-out) and the script keeps its if __name__ == "__main__" guard.

## Try it (PowerShell syntax, same in cmd)
    python code\pqc_stego_benchmark.py --cli --quick --only E1,E4 --backend openssl --out results\h1.xlsx
    python code\pqc_stego_benchmark.py --cli --quick --isolate --out results\h2.xlsx --json results\h2.json

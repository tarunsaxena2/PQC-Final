# Week 2 Day 3: Excel and JSON export, T13, PowerShell usage

## New columns (all appended at the end, so the existing charts still work)
| Sheet | New columns |
|---|---|
| KeyExchange | b_pqc_bytes, b_qkd_bytes, proc_baseline_mib, proc_peak_mib, proc_delta_mib, proc_mem_kind, mem_mode |
| Pipeline | rho, wire_pct_payload, wire_pct_16kib, proc_baseline_mib, proc_peak_mib, proc_delta_mib, proc_mem_kind, mem_mode |
| Raw_Pipeline_Trials | rho and the two wire percent columns per trial |
| Pipeline_Pivot | fourth chart: latency share rho = T_kx / T_total |
| Summary | versions of cryptography, scipy, psutil, liboqs-python; back-end filter; experiments run; memory mode; B_PQC, B_QKD, B_PQC / B_QKD and the B_QKD counting rule |

- rho = t_kx_ms / t_total_ms.
- wire_pct_payload = 100 * wire_bytes / payload_bytes. wire_pct_16kib = 100 * wire_bytes / 16384. The plan says "wire-bytes-to-16-KiB percentage"; both readings are provided, delete the one you do not need.
- B_PQC is public key plus ciphertext (2,272 B for ML-KEM-768). B_QKD is the measured BB84 classical channel. The code counts 2*(n//8) basis bits, plus the sample bytes, plus 1, plus the leaked parity bits, summed over retry sessions. Eq. 6.2 in the report may define it differently: Vaibhav must compare before any number is quoted.

## JSON (T3)
--json now goes through scrub(): keys named sk, ss, ikm, key, k_aes, k_perm, k_mac, dk, secret, password, passphrase, private_key and any bytes value are removed. The file is written as UTF-8. The test tests\test_tool_layer.py::test_t3_json_has_no_secrets checks it.

## T13
    python -m pytest tests -q
runs: --selftest exit 0, --cli --quick exit 0, JSON without secrets, workbook columns, --only, --isolate, facade mock and CLI round trip.

## Capacity note (for Yatharth, Y2)
The console prints capacity as cap // 8 (51,660 B for 20 s) but the Summary sheet stores cap // 8 - 8 (51,652 B). The plan's 51,652 B and the report's 51,660 B are these two numbers. Decide which one is the usable capacity and use only that one everywhere.

## Usage examples (PowerShell)
    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install --only-binary=:all: numpy scipy cryptography matplotlib openpyxl psutil pytest
    python code\pqc_stego_benchmark.py --selftest
    python code\pqc_stego_benchmark.py --cli --quick --out results\quick_run.xlsx --json results\quick_run.json
    python code\pqc_stego_benchmark.py --cli --only E1 --backend openssl --out results\e1_openssl.xlsx
    python code\pqc_stego_benchmark.py --cli --isolate --out results\full.xlsx --json results\full.json
    python code\tool_cli.py keygen --level 768 --out-dir keys
    python code\tool_cli.py hide --carrier cover.wav --file secret.txt --ek keys\ek_768.bin --level 768 --mode pqc --out stego.bin
    python code\tool_cli.py extract --stego stego.bin --dk keys\dk_768.bin --out recovered.txt
    python code\tool_cli.py hide --carrier cover.wav --file secret.txt --ek keys\ek_768.bin --mode hybrid-qkdsim --qkd-key-file qkd_sim.key --out stego.bin
    python code\pqc_stego_benchmark.py          # opens the four-tab GUI
The tool_cli examples run on the mock facade until integration day (stego.bin is not audio yet).
keygen and extract ask for the passphrase with a hidden prompt (at least 8 characters). hide needs none.
For scripts only: $env:PQC_STEGO_PASSPHRASE = "correct horse"  (remove it afterwards: Remove-Item Env:PQC_STEGO_PASSPHRASE).

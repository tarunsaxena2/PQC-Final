# Workbook inventory (Week 1 Day 3, Tarun)

Source: the workbook written by `pqc_stego_benchmark.py --cli --quick`. This structure was read by
running the same script in a sandbox. Confirm it against your own file:

    python docs\week1_week2\tools\inventory_workbook.py results\quick_run.xlsx results\workbook_inventory_actual.md

No result numbers are copied here, only structure.

| Sheet | Columns | Charts |
|---|---|---|
| Summary | free-form: run metadata (date, python, platform, cpu, numpy, liboqs, openssl_mlkem, audio_samples, capacity_bytes, cfg.*), self-test result, headline comparison (speed-up, BB84 classical bytes, ML-KEM-768 bytes) | 0 |
| KeyExchange | label, scheme, backend, pk_bytes, sk_bytes, ct_bytes, wire_bytes, ss_bytes, keygen_ms, encaps_ms, decaps_ms, total_ms, total_std_ms, peak_mem_kib, trials | 2: key-exchange time (log scale), bytes on the classical channel |
| Pipeline | scheme, backend, payload_bytes, embedded_bits, capacity_bits, util_pct, wire_bytes, t_kx_ms, t_kdf_ms, t_aes_ms, t_embed_ms, t_extract_ms, t_total_ms, t_total_std_ms, snr_db, psnr_db, ber, ok, pipeline_peak_mib | 0 |
| Pipeline_Pivot | three small tables by payload (KiB) and scheme: total latency, key-exchange latency, PSNR | 3 line charts |
| Ablation | variant, encrypt, permute, total_ms, psnr_db, entropy, locality, ok | 2: entropy, locality |
| QBER_Sweep | qber_pct, time_ms, sifted, leaked, classical_bytes, sessions, success_rate | 2: post-processing time, leaked bits |
| Raw_Pipeline_Trials | same columns as Pipeline plus trial | 0 |

## What the workbook already has for plan v7

- E1: keygen, encaps, decaps, total time with standard deviation, key and ciphertext sizes, wire bytes.
- E2: time per stage (kx, kdf, aes, embed, extract, total), wire bytes, PSNR, SNR, BER, raw trials.
- E3 (ablation) and E4 (QBER sweep) sheets.

## What is missing (feeds the code-gap list and issue log)

| Gap | Where | Note |
|---|---|---|
| Latency share rho | Pipeline | derivable: t_kx_ms / t_total_ms (V7-5) |
| Wire percent of payload | Pipeline | derivable from wire_bytes and payload_bytes (T2) |
| Process-level memory (psutil peak_wset), idle baseline, delta | KeyExchange, Pipeline | only peak_mem_kib and pipeline_peak_mib exist (V7-6) |
| Software versions | Summary | cryptography, scipy, psutil missing (V7-9) |
| Sheets for E5 to E9 | none | not implemented |
| Machine spec sheet | none | use tools\collect_machine_spec.py output |
| Back-end label per result | KeyExchange has backend, Summary has liboqs yes/no | liboqs rows must be marked as the headline (V7-1) |

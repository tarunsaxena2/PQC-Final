# 3.7 Evaluation design

Nine experiments. Sir's core: E1, E2, E4, E8 and the QKD note. Extras: E3, E5, E6, E7, E9.

| ID | Measures | Trials | Sheet |
|---|---|---|---|
| E1 | keygen, encaps, decaps time; key and ciphertext sizes; B_PQC and B_QKD; memory | 100 | KeyExchange |
| E2 | end-to-end pipeline, four schemes, 1 / 4 / 8 / 16 / 32 KiB: time per stage, rho = T_kx / T_total, wire bytes, memory, PSNR, BER | 30 | Pipeline, Pipeline_Raw_Trials |
| E4 | BB84 QBER sweep 0 to 13% | 30 per point | QBER_Sweep |
| E5 to E7 | imperceptibility, step-size sweep, robustness | see 6.6, 6.9 | E5, E6, E7 |
| E8 | hide / extract round trip, overhead, tamper | see 6.10 | E8_Container |
| E9 | steganalysis | see 6.12b | E9_Steganalysis |

Method: every experiment runs in a fresh python.exe started by the harness; 3 warm-ups first; time.perf_counter; population standard deviation. Memory is measured three ways: tracemalloc (Python heap only), psutil peak working set (process level) and an idle-process baseline; the report gives the delta and the raw peak. Correctness tests T1 to T16 must pass before any benchmark. No secret is written to the Excel or JSON files.

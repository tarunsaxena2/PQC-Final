# E2 run record (Week 3 Day 2)

E2 was run by Vaibhav on his laptop, not by you. Data is in the repo (dev-vaibhav): results/vaibhav/e2_vaibhav-laptop_20261208.json, sheets Pipeline and Pipeline_Raw_Trials (600 rows = 4 schemes x 5 payloads x 30 trials).

| Check | Result |
|---|---|
| Schemes | QKD (BB84-sim), PQC-768, PQC-1024, Hybrid (ML-KEM-768 + BB84-sim) |
| Payloads | 1, 4, 8, 16, 32 KiB |
| Trials | 30 per cell |
| Columns | stage times, rho, wire bytes, wire % of payload and of 16 KiB, PSNR, SNR, BER, tracemalloc peak, process delta |
| BER | 0.000000 in all 20 cells |
| Latency share rho | PQC-768 0.0049 to 0.0056; PQC-1024 0.0065 to 0.0075; QKD-sim 0.0057 to 0.0072; Hybrid 0.0105 to 0.0126 |
| Total per run | about 129 to 150 ms; embed 81 to 93 ms; extract 47 to 56 ms |
| Back-end | liboqs 0.16.0 (liboqs-python 0.16.0.2) |

Open: the sheet name is "Pipeline" (20 rows). Plan item T1 also asks for "peak memory over 10+ runs": the delta column shows one value per cell; confirm with Vaibhav that it is the max over the runs.

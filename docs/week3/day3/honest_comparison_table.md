# Honest comparison table (QKD-sim vs PQC), numbers from final_results.xlsx

Machine: i5-12450H, Windows 11 (10.0.26300), Python 3.14.5, liboqs 0.16.0, High performance power plan. Source: E1 (KeyExchange) and E2 (Pipeline).

| Metric | BB84-sim | ML-KEM-768 (liboqs) | ML-KEM-1024 (liboqs) | Hybrid ML-KEM-768 + BB84-sim |
|---|---|---|---|---|
| Key exchange time, E1 (ms) | 0.718 | 0.622 | 0.844 | 1.499 |
| Key exchange time in pipeline, E2 (ms, 1 KiB) | 0.931 | 0.725 | 0.979 | 1.653 |
| Wire bytes, E1 (B) | 648 | 2,272 | 3,136 | 2,920 |
| Wire % of a 16 KiB payload | 3.96 | 13.87 | 19.14 | 17.82 |
| Process memory delta, E1 (MiB) | 0.88 | 0.20 | 0.20 | 1.80 |
| Latency share rho, E2 (1 to 32 KiB) | 0.0057 to 0.0072 | 0.0049 to 0.0056 | 0.0065 to 0.0075 | 0.0105 to 0.0126 |
| Quantum hardware needed | no (classical simulation, not quantum security) | no | no | no |
| Distance limit | not applicable to a simulation; real QKD has one (see QKD note) | none | none | none |

Sentence for the report: PQC sends more bytes than the BB84 classical channel (2,272 B against 648 B in our E1 run, about 3.5 times). Its advantage is no quantum hardware, no distance limit and software deployment. Key exchange is only about 0.5 to 0.8% of the E2 pipeline time for PQC, so the headline claim is deployability, not speed.

Do not mix: the old report said about 739 B, the README says about 946 B, E4 shows 2,191 B at 0% QBER. Define B_QKD (Eq. 6.2) once and use one figure (see docs/week3/day5/discrepancies.md).

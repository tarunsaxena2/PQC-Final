# 6.7 BB84 error-rate sweep (E4)

Experiment E4 runs the BB84 simulation (Section 5.6) for ten error rates from 0 to 13 %, with 30 trials per point, 8,192 qubits per session, the abort threshold at 0.11 and at most 6 sessions per exchange. It was run in a booked window on the Windows timing machine (Intel Core i5-12450H, Windows 11, Python 3.14.5, liboqs 0.16.0, power plan High performance, run 2026-12-08 09:47). The BB84 code has not changed since that run. Table 6.7 gives the results and Figure 6.7 plots them (`report/figures/vaibhav_e4_qber.png`).

**Table 6.7: BB84 simulation against the channel error rate**

| QBER (%) | time (ms) | sifted bits | leaked bits | classical bytes | sessions | success rate | trials |
|---|---|---|---|---|---|---|---|
| 0.0 | 0.77 | 4101 | 107 | 2191 | 1.00 | 100% | 30 |
| 0.5 | 1.18 | 4083 | 242 | 2207 | 1.00 | 100% | 30 |
| 1.0 | 1.83 | 4093 | 384 | 2447 | 1.10 | 100% | 30 |
| 2.0 | 2.78 | 4101 | 665 | 2411 | 1.07 | 100% | 30 |
| 3.0 | 3.36 | 4112 | 958 | 2297 | 1.00 | 100% | 30 |
| 5.0 | 4.89 | 4098 | 1435 | 2356 | 1.00 | 100% | 30 |
| 7.0 | 6.14 | 4099 | 1941 | 2420 | 1.00 | 100% | 30 |
| 9.0 | 7.44 | 4103 | 2372 | 2474 | 1.00 | 100% | 30 |
| 11.0 | 10.02 | 4104 | 2555 | 6063 | 2.60 | 90% | 30 |
| 13.0 | 2.66 | 4086 | 0 | 13125 | 6.00 | 0% | 30 |

This is a software simulation, not quantum security.

**Success.** Up to a channel error rate of 9 % every one of the 30 exchanges succeeded in a single session (the sessions column is 1.00, apart from 1.10 at 1 % and 1.07 at 2 %, where a few exchanges needed a retry; the cause of those retries was not investigated). At 11 %, which is right at the abort threshold, the success rate falls to 90 % and 2.6 sessions are needed on average; at 13 % every session aborts because the sample estimate is above 0.11, all six retries are used and no key is produced. The cut-off is therefore the threshold of the protocol and not a limit of the code.

**Cost rises with the error rate.** The sifted length stays at about 4,100 bits, half of the 8,192 qubits, as Equation 4.2 predicts. The leaked bits, which are the parities that reconciliation reveals, grow from 107 at 0 % to 2,372 at 9 %, and the time from 0.77 ms to 7.44 ms (10.0 ms at 11 %). The classical traffic is almost flat at about 2.2 to 2.5 KB up to 9 % because it is dominated by the exchange of bases (Equation 4.6); it jumps to 6.1 KB at 11 % and 13.1 KB at 13 % because of the retries.

**Efficiency of reconciliation.** Computed from Table 6.7 with the number of bits left after the sample (75 % of the sifted bits) and the binary entropy h(q), the parities revealed (leaked bits minus the 32-bit tag) are 1.42 times the Shannon minimum L·h(q) at 1 % error, 1.45 at 2 %, 1.54 at 3 %, 1.59 at 5 %, 1.70 at 7 % and 1.74 at 9 %. The simple Cascade-style procedure therefore reveals 40 to 75 % more than the theoretical minimum, and the overhead grows with the error rate; production implementations of Cascade are closer to the minimum. The point for this project is not the efficiency but that the key-exchange cost of BB84 grows with the error rate while the cost of ML-KEM does not depend on a channel.

**Eavesdropper.** E4 sweeps the channel error rate without an eavesdropper. The effect of an intercept-resend eavesdropper (about 25 % error on the sifted bits, so every session aborts) is shown by test T16 (Section 6.1).

**What E4 does not show.** It does not show how long a real QKD link takes, because the simulation has no optics and no losses; it shows only the classical processing and the bytes of the protocol steps. Its trial count is 30 per point; the standard deviation is in the results workbook. E1 and E2 use 2,048 qubits per session, a quarter of the size used here, so their classical traffic (Section 6.3) is correspondingly smaller than the 2.2 KB of Table 6.7.

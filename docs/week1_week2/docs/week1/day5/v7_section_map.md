# v7 section map (from the plan's section table and the R4 changes)

## Who writes which section
| Member | Sections |
|---|---|
| Vaibhav | Ch. 1 (1.2, 1.4 to 1.8), 2.2 to 2.4, 3.5, 4.1 to 4.3, 5.2, 5.3 (HKDF), 5.6, 6.1, 6.7, 6.12a |
| Yatharth | 2.1, 2.5, 2.7, 4.5 to 4.7, 5.4 (+ permutation), 5.5, 6.6, 6.9, 6.12b |
| Uday | 2.6, 3.3, 3.4, 4.4, 4.8, 5.3 (AES + HMAC), 6.8, 6.10, 6.12c, abstract, front matter, Appendix C |
| Tarun | 3.1, 3.2, 3.6, 3.7, 5.1, 5.7, 5.8, 6.2 to 6.5, 6.11, 6.12d, Ch. 7, Appendices A and B, reference list |

## Re-mapped in v7 (R4)
- 4.2 and 5.6 (BB84 model and simulator): moved from Uday to Vaibhav.
- 4.4 (AES-CBC with the HMAC equation and GCM option): moved from Vaibhav to Uday.
- 6.7 (BB84 QBER, E4): Vaibhav. 6.8 (ablation, E3): moved to Uday.
- New: 6.9 robustness (E7, Yatharth) and 6.10 hide/extract (E8, Uday). Old 6.9 / 6.10 references shift by two.

## Chapter 6 map
| Section | Content | Owner |
|---|---|---|
| 6.1 | test summary T1 to T16 | Vaibhav |
| 6.2 to 6.5 | benchmark results from the frozen workbook (titles to confirm with the final workbook) | Tarun |
| 6.6 | imperceptibility (E5) | Yatharth |
| 6.7 | BB84 QBER (E4) | Vaibhav |
| 6.8 | ablation (E3) | Uday |
| 6.9 | robustness (E7) | Yatharth |
| 6.10 | hide/extract, integrity, wrong key (E8) | Uday |
| 6.11 | Discussion, with the honest bytes comparison and the latency share from the final run | Tarun |
| 6.12 | security: a threat model (Vaibhav), b detectability (Yatharth), c integrity and implementation (Uday), d deployment limits (Tarun) | four parts |

## V7 changes to present
| ID | Change |
|---|---|
| V7-1 | liboqs-python is mandatory (Must); pip first, manual MSVC build second; headline numbers only from liboqs |
| V7-2 | Python 3.14 stays; a liboqs failure is fixed in the build |
| V7-3 | Modes pqc, hybrid-x25519, hybrid-qkdsim; 1-byte mode field in the header |
| V7-4 | Report says PQC sends more bytes (2,272 B against about 739 B in the old report) |
| V7-5 | Latency share column rho in E2 |
| V7-6 | psutil peak_wset, idle baseline and delta |
| V7-7 | Sir's core E1, E2, E4, E8 plus QKD note; E3 to E9 extras; cut order E9, E7, E5/E6 depth |
| V7-8 | Tarun's second-machine run is Stretch; claims-register template Week 3 Day 1 |
| V7-9 | All versions recorded per result sheet; docstring vs report cryptography version fixed |
| V7-10 | Software and URL-only references get a version and access date |

## Windows / Python 3.14 rules (one line each)
Windows 10/11 64-bit only; Python 3.14.x on all four machines; PowerShell commands; pathlib for paths; fresh python.exe per experiment; psutil peak_wset, not the Linux resource module; multiprocessing code under if __name__ == "__main__"; dk stored passphrase-encrypted (scrypt).

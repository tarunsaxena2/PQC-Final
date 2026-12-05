# JSON format for E1 and E4 (one file per experiment)

Same names as the workbook sheets KeyExchange (E1) and QBER_Sweep (E4) in pqc_stego_benchmark.py v2.
The harness already writes this structure with --json. Units: ms, bytes, MiB. UTF-8. No secrets.

## File names
    e1_<machine>_<yyyymmdd>.json     e4_<machine>_<yyyymmdd>.json

## E1 file
    {
      "meta": { ... see below ... },
      "kex": [ one row per scheme and back-end ]
    }

ML-KEM row keys (all required unless marked optional):
    scheme            "ML-KEM-512" | "ML-KEM-768" | "ML-KEM-1024" | "X25519+ML-KEM-768"
    backend           "liboqs" | "openssl" | "pure"
    pk_bytes, sk_bytes, ct_bytes, wire_bytes (public key + ciphertext), ss_bytes
    keygen_ms, encaps_ms, decaps_ms, total_ms, total_std_ms      (mean and standard deviation over trials)
    peak_mem_kib      tracemalloc peak
    trials            30 or more (pure-Python at least 10)
    b_pqc_bytes       same as wire_bytes
    proc_baseline_mib, proc_peak_mib, proc_delta_mib, proc_mem_kind, mem_mode
                      psutil values from a fresh process. proc_delta_mib is empty (null) where the OS has no peak_wset
BB84-sim row: same keys, scheme "BB84-sim", backend "simulation", plus qubits, sessions, b_qkd_bytes.

Example row (values only illustrate the format):
    {"scheme": "ML-KEM-768", "backend": "liboqs", "pk_bytes": 1184, "sk_bytes": 2400, "ct_bytes": 1088,
     "wire_bytes": 2272, "ss_bytes": 32, "keygen_ms": 0.0, "encaps_ms": 0.0, "decaps_ms": 0.0,
     "total_ms": 0.0, "total_std_ms": 0.0, "peak_mem_kib": 0.0, "trials": 30, "b_pqc_bytes": 2272,
     "proc_baseline_mib": 0.0, "proc_peak_mib": 0.0, "proc_delta_mib": 0.0,
     "proc_mem_kind": "peak_wset", "mem_mode": "isolated"}

## E4 file
    { "meta": { ... }, "qber": [ one row per QBER point ] }
Row keys: qber_pct, time_ms, sifted, leaked, classical_bytes, sessions, success_rate
(each is the mean over the trials of that point). Also add "trials" (30 or more per point); extra keys are ignored by the workbook.

## meta (both files)
    date, python, platform, cpu, cores_physical, cores_logical, ram_gib      (collect_machine_spec.py gives these)
    cryptography, numpy, scipy, psutil, liboqs_python, liboqs (true / false), liboqs_version
    backend_filter   what you ran, e.g. "liboqs"
    mem_mode         "isolated" for a fresh process per experiment
    power_plan       Windows power plan name, to show it was High performance

## Not allowed anywhere in the file
Keys named sk, ss, ikm, key, k_aes, k_perm, k_mac, dk, secret, password, passphrase, private_key, and any raw key bytes.
(sk_bytes, ss_bytes and similar size fields are fine.)

## What happens next
The final merge of these files into final_results.xlsx and one JSON is a Week 3 Day 5 task. That merge script is not written yet.
This format is fixed now so that it can be written against it.

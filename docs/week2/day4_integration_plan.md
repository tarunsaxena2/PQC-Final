# Week 2 Day 4: integration day (you are the single integrator)

Interface: docs\facade_interface_v2.md (passphrase, backend, level 512/768/1024 to header 1/2/3, zeroise, banner).
Vaibhav's key-layer function names are in code\facade_real_template.py. His code was not seen: check the names and return values in his note first.

Blocked until Vaibhav, Yatharth and Uday have working modules behind the frozen interfaces. Nothing here can be finished alone.

## Before the day
- [ ] Facade spec frozen by all four, including the optional qkd_key_file and out arguments
- [ ] Each owner pushes their module to their own branch and tells you the module names
- [ ] code\facade_real_template.py copied to code\facade_real.py (fill the TODO imports)

## On the day, in this order
1. Replace the stubs one layer at a time. After each layer run:
       python code\e2e_all_modes.py            (mock)
       $env:FACADE = "facade_real"; python code\e2e_all_modes.py     (real, PowerShell)
2. Switch the import in code\tool_cli.py and code\gui_tabs.py to facade_real.
3. Run keygen, hide, extract in all three modes from the CLI, then in the GUI. Run the T12 smoke test.
4. Log every failure in the bug list below against the owner. Each owner fixes only their own module.
5. Run python -m pytest tests -q at the end.

## Who gets which bug
| Failure area | Owner |
|---|---|
| keygen, encaps, decaps, HKDF, hybrid modes, QKD key file, dk storage | Vaibhav |
| embed, extract, permutation, capacity, WAV, payload too large | Yatharth |
| header, mode byte, AES, HMAC, tamper, wrong key, empty payload | Uday |
| facade glue, CLI, GUI, harness, Excel, JSON | Tarun |

e2e_all_modes.py already prints this owner next to every failed check and writes results\e2e_report.csv. Use docs\bug_log_template.csv for the written bug list.

## Output of the day
Working end-to-end tool + bug list by module (results\e2e_report.csv and the bug log).

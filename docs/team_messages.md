# Messages for the team

## Status of messages (what was sent)
- Vaibhav: reply sent (text below). Nothing was sent to Uday: you are not talking to him yet.
- Yatharth: reply drafted (text below). Check whether it was sent. It promises a PR to main and a SHA256 hash of the script.

## To Vaibhav (SENT)
1. Facade will use your in-memory functions and file-based wrappers. Three changes in the facade: keygen and extract get a passphrase (min 8 characters, CLI by prompt, never on the command line), a backend flag is passed through, and ss is wiped with zeroise_all after extract. Level mapping {512:1, 768:2, 1024:3} lives in one place in the facade.
2. hybrid-x25519 (1120 B ciphertext): my vote is A (header +32 bytes, header length decided by the mode byte). The header is Uday's module, so the final decision is his. I have not talked to Uday yet, you can ask him too.
3. E1 and E4 on your machine are fine. For E2 I take a slot on your machine on Tuesday afternoon, because timing must be on one machine. Tell me how I run it there (side by side or remote). Everyone runs collect_machine_spec.py and fills the table.
4. JSON format for E1 and E4 is in e1_e4_json_format.md (also in docs\e1_e4_json_format.md).

## To Yatharth (DRAFT, check if sent)
1. Issue log is not a shared sheet yet. It is results/issue_log.csv on my branch tarun/tool-benchmark. A PR to main is coming. Until then add your 5 issues at the end with the next ID (columns: ID, date, reporter, module, description, severity, owner, status). Capacity is known: the console prints 51,660 B (cap // 8), the Excel Summary stores 51,652 B (cap // 8 - 8) for a 20 s clip. You decide the usable capacity (Y2).
2. Official script: code/pqc_stego_benchmark.py on my branch (v1 is 50,591 bytes). It reaches main through the PR. Do not edit your copy meanwhile. Compare with: Get-FileHash code\pqc_stego_benchmark.py -Algorithm SHA256
3. .bib: I have no newer version yet and I am checking the Drive. Papers 35 and 36 may be the 2 missing entries but I have not verified that. references.bib is fine with me if everyone uses one name and no file keeps the old name.
4. Status sheet is results/status_sheet.csv for now. I will send a shared sheet link once it exists.

## Before sending anything
    git fetch origin
    git show origin/dev-vaibhav:notes/vaibhav/week2/day1_selector_and_keygen.md
    Get-FileHash code\pqc_stego_benchmark.py -Algorithm SHA256

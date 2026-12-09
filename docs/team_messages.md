# Messages for the team

## Vaibhav's update (received)
Per his message: key layer pushed on dev-vaibhav (selector, passphrase-encrypted dk, hybrid X25519 + ML-KEM-768, BB84-sim, tests T1 to T4 and T16, ML-DSA demo, E1 and E4 runners), 221 passed, 1 skipped, 1 xfailed, 1 xpassed after merging main (not verified by me).
He proposes: Mon 7 Dec E1 (him), Tue 8 Dec morning E4 (him), Tue afternoon E2 (you, on his laptop: you send the command, he runs it and sends the JSON back).
He asks: capacity decision, are his E1/E4 JSON extras OK, passphrase prompt in tests, when are the harness flags pushed, when is integration day.
Earlier: your reply to him about the facade, machine and JSON format was sent. Nothing was sent to Uday.

## Reply to Vaibhav (DRAFT, edit the dates and promises to what you can keep)
Thanks Vaibhav.

1. Timing windows: theek hai. Mon 7 Dec E1 (tu), Tue 8 Dec morning E4 (tu), Tue afternoon E2 (main, teri machine par, tu command chalayega aur JSON bhejega). Exact command aur dry run docs/e2_command_for_vaibhav.md mein hai. Usse pehle v2 script origin par push karta hoon, taaki dono machine par same file ho (SHA256 match). Us window mein koi aur timing job nahi chalega.

2. File hygiene: samajh gaya. Ek checker banaya hai (check_repo_hygiene.py): BOM aur conflict markers dhundta hai, --fix-bom se BOM hata deta hai. Merge ke baad ek baar chala lena.

3. Capacity: mera vote 51,660 B (raw capacity, frames x 480 / 8, jaisa Yatharth ka capacity() deta hai). Script ka Summary 51,652 likhta hai kyunki wahan ek fixed "- 8" hai. Script ka build_bits sirf 4-byte length prefix lagata hai, 8 nahi, to "8-byte prefix" wali wajah code se match nahi karti. Decision Yatharth aur team ka hai. Decide hote hi script ki ek line badal dunga. Detail: docs/capacity_decision.md.

4. JSON extras theek hain. merge_results.py ban gaya: extra rows, extra keys, out-of-order QBER points aur BOM handle karta hai. Workbook mein bb84_ms, qubits, sessions (E1) aur time_std_ms, trials (E4) columns jod diye hain. Ek asli E1 aur ek asli E4 sample origin par push kar de, taaki main asli file par merge test karun.

5. Prompt wala test: fix kiya. Windows par getpass console se seedha padhta hai, stdin redirect ko ignore karta hai, isliye test wahan ruk jata tha. Ab CLI prompt nahi karta jab PQC_STEGO_NO_PROMPT=1 ho ya stdin terminal na ho, aur tests env var se passphrase dete hain. --only, --isolate aur Summary columns wale tests purani script par fail honge. V2 script aur tests saath push karunga.

6. Push: v2 script (--only, --isolate, merged GUI) test ke baad Monday ke andar push karta hoon, Tuesday ke E2 se pehle. Integration day: jis din Yatharth ka audio aur Uday ka container origin par aa jayein aur apne tests pass karein. Unke module names mujhe ek din pehle chahiye.

## To Yatharth (DRAFT from before, check whether it was sent)
1. Issue log is not a shared sheet yet. It is results/issue_log.csv on my branch tarun/tool-benchmark. A PR to main is coming. Until then add your issues at the end with the next ID.
2. Official script: code/pqc_stego_benchmark.py on my branch. Compare with: Get-FileHash code\pqc_stego_benchmark.py -Algorithm SHA256
3. .bib: I have no newer version yet. references.bib is fine with me if everyone uses one name.
4. Capacity: see docs/capacity_decision.md. 51,660 B is raw capacity, 51,652 B is the script's Summary value with a fixed minus 8.

## Before sending anything
    git fetch origin
    Get-FileHash code\pqc_stego_benchmark.py -Algorithm SHA256

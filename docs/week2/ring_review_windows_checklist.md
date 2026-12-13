# Week 2 Day 5: ring review of Vaibhav's key layer (you review Vaibhav), run on Windows

Branch with the key layer: dev-vaibhav (folder code\key_layer\). In your own checkout it is not there, so clone it next to your project:

    cd C:\Users\Lenovo
    git clone -b dev-vaibhav https://github.com/tarunsaxena2/PQC-Final PQC-Final-vaibhav
    cd PQC-Final-vaibhav
    py -3.14 -m venv venv
    venv\Scripts\activate.bat
    pip install -r requirements.txt
    python -m pytest tests -q

| Step | Check | Result (pass / issue) | Note |
|---|---|---|---|
| 1 | pytest result: passed / failed / skipped | | |
| 2 | T1 key agreement 512, 768, 1024 (tests\test_t1*.py) | | |
| 3 | T2 cross back-end, FIPS 203 sizes | | |
| 4 | T3 implicit rejection: wrong ciphertext gives a different secret, no exception | | |
| 5 | T4 HKDF: 64 B, K_AES 16 + K_perm 16 + K_MAC 32, key separation | | |
| 6 | T16 BB84-sim: agrees without Eve, QBER rises with Eve | | |
| 7 | Read code\key_layer\selector.py: a non-liboqs run is labelled "NOT the liboqs result" | | |
| 8 | Read code\key_layer\dk_storage.py: scrypt, passphrase, no secret written to a log | | |
| 9 | Read code\key_layer\modes.py: mode byte values equal those in code\container_header.py | | |
| 10 | Run: python code\tool_cli_real.py selftest | | |

Write the issues into the issue log (results\issue_log.csv: ID, date, reporter, module, description, severity, owner, status). Sign the review in notes\review_tool_layer.md or in a new file notes\review_key_layer_signed.md with the date.

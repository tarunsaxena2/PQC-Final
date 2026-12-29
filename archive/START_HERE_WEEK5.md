# Week 5 (v8) - Tarun's files

Copy the folders of this zip into the project root (nothing existing is overwritten), then:

    git switch -c v2-hardening
    python -m pytest tests\test_tool_cli_v2.py tests\test_workbook_v2.py -q
    python code\tool_cli_v2.py --mock backends
    python code\tool_cli_v2.py selftest

Typical flow (real):

    python code\tool_cli_v2.py keygen --out keys
    python code\tool_cli_v2.py sign-keygen --out keys
    python code\tool_cli_v2.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --out stego.wav --ct-file ct.bin --sign keys\sender_sign.sk
    python code\tool_cli_v2.py extract --stego stego.wav --dk keys\receiver_768.dk.enc --out got.txt --ct-file ct.bin --verify keys\sender_sign.vk

Order of work: docs\week5\facade_v2_spec.md (sign-off) -> D3 checklist -> `tools\make_workbook_v2.py` -> `scripts\claims_v2.py`
-> `tools\build_exe_v2.bat` -> T15 (Vaibhav) -> `scripts\release_v2.bat`. See docs\week5\week5_tarun_task_map.md.

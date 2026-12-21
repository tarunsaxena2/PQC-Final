# T15 - clean install on Tarun's v2 package (Vaibhav runs it)
Tarun sends the zip made by `scripts\release_v2.bat` (or the tagged repo) and, if built, `dist\pqc_stego_v2.exe`.
1. New Windows user account or clean machine; no venv, no earlier project copy.
2. Follow README install steps only (nothing from memory). Note every step that failed or was unclear. `pip install -r requirements.txt` installs `liboqs-python` and `reedsolo`; the first `import oqs` builds liboqs, which needs Git, CMake on PATH and the Visual Studio C++ Build Tools (run it from an "x64 Native Tools Command Prompt"). On a machine without them record that as a finding: the tool must then report liboqs as not available and the liboqs tests must skip, not crash.
3. `tools\clean_install_test.bat` then `python code\tool_cli_v2.py selftest` and `python code\tool_cli_v2.py backends`.
4. Run the three flows with `--container v2` (steps in `container_v2_integration.md`): `hide --ct-file`, `sign-keygen` + `hide --sign` + `pin-add` + `extract --verify --pin-store --sender`, wrong sender (expect exit 3).
5. If the exe exists: `pqc_stego_v2.exe backends` and one full round trip.
6. Write the result (pass/fail per step, Windows version, date) in `results\vaibhav\t15_v2_log.txt` and tell Tarun. Tarun fixes, then freezes and tags.

# T15 clean install: exact steps for Vaibhav (Week 5 D5)

Run this only after Tarun has frozen the package (the zip from `scripts\release_v2.bat`, or the tagged repository). The log name MUST be
`results\vaibhav\t15_v2_log.txt` (the readiness table looks for a name or folder with "v2"). Use `notes\vaibhav\week5\t15_log_template.txt`
as the template; do not name the template with "v2" or the readiness check will think T15 is done.

## 0. Prepare a clean place
Windows Sandbox (Windows Pro/Enterprise: turn on "Windows Sandbox" in Windows Features, restart, open it) or a new Windows user account.
Nothing from the project, no venv, no Python on the account if possible.

## 1. Install the tools (Command Prompt inside the sandbox or new account)
```
winget install Python.Python.3.14
winget install Git.Git
winget install Microsoft.VisualStudio.2022.BuildTools --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools"
winget install Kitware.CMake
```
If `winget` is not available inside Windows Sandbox, download the same four installers from python.org, git-scm.com, cmake.org and visualstudio.microsoft.com (Build Tools with the C++ workload).
Close the window and open a NEW Command Prompt so PATH is refreshed. Check:
```
py -3.14 --version
git --version
cmake --version
```

## 2. Get the frozen package
Unzip Tarun's package to `C:\pqc` (or `git clone https://github.com/tarunsaxena2/PQC-Final C:\pqc` and `git checkout v2-hardening-final` once the tag exists).
```
cd C:\pqc
```

## 3. Follow the README install steps ONLY (nothing from memory)
Write down every step that failed or was unclear. IMPORTANT: `pip install -r requirements.txt` installs the Python package `liboqs-python==0.16.0.2` but does NOT build the liboqs C library.
The build happens on the FIRST `import oqs` and needs Git, CMake and the Visual Studio C++ Build Tools. Do the install and the first import in the
**x64 Native Tools Command Prompt for VS 2022** (Start menu, appears after the Build Tools are installed), not in a plain prompt:
```
py -3.14 -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
python -c "import oqs; print(oqs.oqs_version())"
```
The last command takes several minutes the first time (it clones and builds liboqs, internet needed) and must print `0.16.0`.
Details, versions used and the manual build: `notes\vaibhav\week5\liboqs_windows_build.md`.

If `import oqs` fails (no MSVC or CMake, no internet): the tool and pytest still run, but on the pure-Python back-end and every result says "NOT the liboqs result".
That is **not a pass**: record T15 as FAIL, copy the exact error text into the log, fix the build (see the note) and run the whole T15 again.

## 3b. Tests and the clean-install script
```
python -m pytest tests -q
tools\clean_install_test.bat
python code\tool_cli_v2.py selftest
python code\tool_cli_v2.py backends
```
`backends` must list liboqs (if it lists only pure-python, the liboqs build did not work: FAIL). Pass means: 0 failed, selftest OK, liboqs listed.

## 4. The three flows with `--container v2`
Use passphrases of 8 or more characters. To avoid typing mistakes at the two prompts, set them once: `set PQC_STEGO_PASSPHRASE=receiver-pass-123` and `set PQC_STEGO_SIGN_PASSPHRASE=sender-pass-123` (test values only; close the window afterwards). Replace the carrier path with any WAV in `audio\carriers`.
```
echo clean install test message > m.txt
python code\tool_cli_v2.py --container v2 keygen --out keys
python code\tool_cli_v2.py --container v2 sign-keygen --out keys --name alice
python code\tool_cli_v2.py --container v2 sign-keygen --out keys --name mallory
```
Write down the two fingerprints that are printed.

Flow A (hide with `--ct-file`, no signature):
```
python code\tool_cli_v2.py --container v2 hide --carrier audio\carriers\music1.wav --file m.txt --ek keys\receiver_768_hybrid.ek --out s_a.wav --ct-file ct_a.bin
python code\tool_cli_v2.py --container v2 extract --stego s_a.wav --dk keys\receiver_768_hybrid.dk.enc --ek keys\receiver_768_hybrid.ek --ct-file ct_a.bin --out got_a.txt
type got_a.txt
```
Flow B (signed, pinned, verified):
```
python code\tool_cli_v2.py --container v2 hide --carrier audio\carriers\music1.wav --file m.txt --ek keys\receiver_768_hybrid.ek --out s_b.wav --ct-file ct_b.bin --sign keys\alice.sigsk.enc
python code\tool_cli_v2.py --container v2 pin-add --store pins.json --name alice --vk keys\alice.sigvk --fingerprint ALICE-FINGERPRINT
python code\tool_cli_v2.py --container v2 extract --stego s_b.wav --dk keys\receiver_768_hybrid.dk.enc --ek keys\receiver_768_hybrid.ek --ct-file ct_b.bin --verify --pin-store pins.json --sender alice --out got_b.txt
```
Expected: `Sender signature: VALID`, `File recovered`.

Flow C (wrong sender; must fail with exit code 3 and no output file):
```
python code\tool_cli_v2.py --container v2 pin-add --store pins_wrong.json --name alice --vk keys\mallory.sigvk --fingerprint MALLORY-FINGERPRINT
python code\tool_cli_v2.py --container v2 extract --stego s_b.wav --dk keys\receiver_768_hybrid.dk.enc --ek keys\receiver_768_hybrid.ek --ct-file ct_b.bin --verify --pin-store pins_wrong.json --sender alice --out got_c.txt
echo exit code %ERRORLEVEL%
dir got_c.txt
```
Expected: `Error: sender signature is not valid ...`, exit code 3, `File Not Found`.
Also check: `pin-add` with a wrong fingerprint prints "nothing was pinned" (exit 4).

## 5. The exe, if Tarun built it
```
dist\pqc_stego_v2.exe backends
```
and one full round trip with the exe (keygen, hide, extract). Note that the exe bundles the `oqs.dll` of the machine that built it.

## 6. Write the log and send it
Fill `t15_log_template.txt`, save as `results\vaibhav\t15_v2_log.txt` (pass or fail per step, Windows version from `ver`, date, Python version, liboqs version), commit it on `dev-vaibhav`, and tell Tarun.

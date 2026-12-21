# liboqs on Windows: how it was built, what it needs, what to do if it fails

Written for Tarun (README / Appendix A) and for the clean-install test (T15). Facts below are from the Week 1 Day 1 note (`notes/vaibhav/day1_liboqs.md`) and the machine that produced the results.

## What was used (the machine that produced the results)
| Item | Version |
|---|---|
| Windows | 11, 26H2 (build 26300) |
| Python | 3.14.5 (venv) |
| liboqs-python | 0.16.0.2 (pinned in `requirements.txt`) |
| liboqs (C library) | 0.16.0, built automatically by liboqs-python |
| Visual Studio Build Tools | 2022, 17.14.45, with the C++ workload (MSVC 19.44.35230) |
| CMake | 4.4.4 |
| Git | 2.53.0 |

## How it was built: nothing manual
```
pip install -r requirements.txt          (installs the Python package only; it does not build liboqs)
python -c "import oqs; print(oqs.oqs_version())"
```
The second command was run from the **x64 Native Tools Command Prompt for VS 2022**. On the first `import oqs`, liboqs-python clones liboqs, builds it
with CMake and MSVC and installs it under the user profile (this takes several minutes and needs internet and Git). No manual cmake flags were needed.
Check the result:
```
python -c "import oqs; print(oqs.oqs_version()); print([k for k in oqs.get_enabled_kem_mechanisms() if 'ML-KEM' in k]); print([s for s in oqs.get_enabled_sig_mechanisms() if 'ML-DSA' in s])"
```
Expected: `0.16.0`, ML-KEM-512/768/1024 and ML-DSA-44/65/87. (The line "liboqs-python faulthandler is disabled" is harmless.)

## What a machine needs before the first `import oqs`
1. Git on PATH.
2. CMake on PATH.
3. Visual Studio Build Tools 2022 with the **Desktop development with C++** workload (MSVC compiler, Windows SDK).
4. A prompt where `cl` works: use the "x64 Native Tools Command Prompt for VS 2022" (or any prompt that has run `vcvars64.bat`). A plain Command Prompt can fail to find the compiler.
Install with winget if needed:
```
winget install Git.Git
winget install Kitware.CMake
winget install Microsoft.VisualStudio.2022.BuildTools --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools"
```
Then open a NEW x64 Native Tools prompt.

## What happens if the build cannot run
liboqs-python then calls `SystemExit(1)` at import time (not an ImportError). Before the fix of 20 Dec this stopped pytest at collection ("no tests ran").
Now the key layer treats it as "liboqs is not available": the pure-Python back-end still works, every liboqs test is skipped, and every result is labelled
"NOT the liboqs result". That is a safe fallback for development, **not a pass for T15**: liboqs is mandatory for headline results and for ML-DSA signing,
so a T15 run where `import oqs` fails must be recorded as FAIL with the exact error text.

## If the automatic build fails: manual build
```
git clone --depth 1 --branch 0.16.0 https://github.com/open-quantum-safe/liboqs.git
cd liboqs
cmake -S . -B build -DBUILD_SHARED_LIBS=ON -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS=TRUE -DOQS_USE_OPENSSL=OFF -DCMAKE_INSTALL_PREFIX=%USERPROFILE%\_oqs
cmake --build build --config Release
cmake --install build --config Release
set OQS_INSTALL_PATH=%USERPROFILE%\_oqs
set PATH=%USERPROFILE%\_oqs\bin;%PATH%
python -c "import oqs; print(oqs.oqs_version())"
```
`OQS_INSTALL_PATH` makes liboqs-python use that build and skip its own. ML-KEM and ML-DSA are in the default algorithm set.
`-DOQS_USE_OPENSSL=OFF` is needed only if OpenSSL headers are missing. The exact flags are from the plan; the automatic route above is the one that was actually used on the project machine.

## The exe
`tools\build_exe_v2.bat` copies the `oqs.dll` of the building machine next to the exe (`tools\pyi_rth_oqs.py`); an exe built on a machine without liboqs has no ML-KEM from liboqs.

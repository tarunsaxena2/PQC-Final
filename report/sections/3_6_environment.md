# 3.6 Software environment and dependencies

| Item | Value |
|---|---|
| Operating system | Windows 10 / 11, 64-bit (results machine: Windows 11, build 10.0.26300) |
| Python | 3.14.x (results: 3.14.5) |
| ML-KEM back-ends | liboqs 0.16.0 via liboqs-python 0.16.0.2 (headline); pure-Python (validation only); OpenSSL through the cryptography wheel (not headline) |
| Libraries | cryptography 50.0.2, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, openpyxl 3.1.5, psutil 7.2.2, pytest 9.2.0 |
| Build tools for liboqs | Git, CMake, Visual Studio C++ Build Tools |
| Other | ffmpeg (for the MP3 and resampling experiment), PyInstaller (packaging) |

Versions are pinned in requirements.txt and recorded in every result sheet. Fix the mismatch: the old code docstring said cryptography >= 47 and the old report 50.0.2; final_numbers.md in the repo lists cryptography 51.0.0 and Python 3.14.10, which differs from the results sheet (50.0.2, 3.14.5). Use the results sheet and say which machine each list belongs to.

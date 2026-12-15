@echo off
cd /d C:\Users\Lenovo\PQC-Final
call venv\Scripts\activate.bat
if not exist results mkdir results

echo [1/8] Machine and versions
(systeminfo | findstr /B /C:"OS Name" /C:"OS Version" /C:"Total Physical Memory") > results\machine.txt 2>&1
powershell -NoProfile -Command "Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors" >> results\machine.txt 2>&1
python --version >> results\machine.txt 2>&1
pip list | findstr /I "numpy scipy cryptography openpyxl matplotlib psutil liboqs pytest" >> results\machine.txt 2>&1
python -c "import oqs; print(oqs.oqs_version(), oqs.oqs_python_version()); print([k for k in oqs.get_enabled_kem_mechanisms() if 'ML-KEM' in k]); print([s for s in oqs.get_enabled_sig_mechanisms() if 'ML-DSA' in s])" >> results\machine.txt 2>&1

echo [2/8] Tests (Table 6.1)
pytest tests -v > results\pytest_full.txt 2>&1
findstr /C:" passed" /C:" failed" /C:"FAILED" /C:"SKIPPED" results\pytest_full.txt > results\pytest_summary.txt

echo [3/8] Final E1 + E2 run (High performance power plan)
powercfg /setactive SCHEME_MIN
cd code
python pqc_stego_benchmark.py --cli --trials 30 --pipe-trials 30 --audio ..\audio\carriers\music1.wav --out ..\results\results_final.xlsx --json ..\results\results_final.json > ..\results\run_final.txt 2>&1

echo [4/8] One run per clip
for %%f in (..\audio\carriers\*.wav) do python pqc_stego_benchmark.py --cli --trials 10 --pipe-trials 30 --audio "%%f" --out "..\results\%%~nf.xlsx" --json "..\results\%%~nf.json" > "..\results\%%~nf_log.txt" 2>&1

echo [5/8] E5, E6, E7, E9 (works only if these flags exist in your code)
python pqc_stego_benchmark.py --cli --only E5 --backend liboqs --out ..\results\e5.xlsx --json ..\results\e5.json > ..\results\e5_log.txt 2>&1
python pqc_stego_benchmark.py --cli --only E6 --backend liboqs --out ..\results\e6.xlsx --json ..\results\e6.json > ..\results\e6_log.txt 2>&1
python pqc_stego_benchmark.py --cli --only E7 --backend liboqs --out ..\results\e7.xlsx --json ..\results\e7.json > ..\results\e7_log.txt 2>&1
python pqc_stego_benchmark.py --cli --only E9 --backend liboqs --out ..\results\e9.xlsx --json ..\results\e9.json > ..\results\e9_log.txt 2>&1
cd ..
powercfg /setactive SCHEME_BALANCED

echo [6/8] Clip details (Table 4.4)
python -c "import wave,glob; [print(f, round(wave.open(f).getnframes()/wave.open(f).getframerate(),1),'s', wave.open(f).getframerate(),'Hz', wave.open(f).getnchannels(),'ch', wave.open(f).getsampwidth()*8,'bit') for f in glob.glob(r'audio\carriers\*.wav')]" > results\clips.txt 2>&1

echo [7/8] Sheet names and command options (Appendix A and B)
python -c "import openpyxl; print(openpyxl.load_workbook(r'results\results_final.xlsx').sheetnames)" > results\sheetnames.txt 2>&1
python code\pqc_stego_benchmark.py --help > results\help_main.txt 2>&1
python code\pqc_stego_benchmark.py keygen --help > results\help_keygen.txt 2>&1
python code\pqc_stego_benchmark.py hide --help > results\help_hide.txt 2>&1
python code\pqc_stego_benchmark.py extract --help > results\help_extract.txt 2>&1

echo [8/8] Report-table tool location
dir /s /b *make_report_tables* > results\tools_found.txt 2>&1

echo.
echo DONE. Send the files from the results folder (machine, pytest_full, results_final.json/xlsx, clips, sheetnames, help_*).
pause

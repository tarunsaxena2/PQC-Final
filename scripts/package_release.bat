@echo off
REM Week 4 Day 4: package the tool, results and logs into dist\PQC_Stego_package.zip. NOT run on Windows by the author: check the zip content.
REM Run from the project folder (CMD). Secret keys and the venv are excluded.
cd /d %~dp0..
if exist dist\package rmdir /s /q dist\package
mkdir dist\package
robocopy code dist\package\code /E /XD __pycache__ /XF *.pyc /NFL /NDL /NJH /NJS
robocopy tests dist\package\tests /E /XD __pycache__ /XF *.pyc /NFL /NDL /NJH /NJS
robocopy tools dist\package\tools /E /XD __pycache__ /XF *.pyc /NFL /NDL /NJH /NJS
robocopy scripts dist\package\scripts /E /NFL /NDL /NJH /NJS
robocopy dashboard dist\package\dashboard /E /XD __pycache__ /NFL /NDL /NJH /NJS
robocopy results dist\package\results /E /XF *.dk *.ek *.key /NFL /NDL /NJH /NJS
robocopy report dist\package\report /E /NFL /NDL /NJH /NJS
robocopy audio\carriers dist\package\audio\carriers /E /NFL /NDL /NJH /NJS
robocopy audio\stego_samples dist\package\audio\stego_samples /E /NFL /NDL /NJH /NJS
copy requirements.txt dist\package\ >nul
copy requirements_dashboard.txt dist\package\ >nul
copy README.md dist\package\ >nul 2>&1
copy docs\week4\limitations_note.md dist\package\ >nul
if exist .streamlit robocopy .streamlit dist\package\.streamlit /E /NFL /NDL /NJH /NJS
if exist dist\pqc_stego.exe copy dist\pqc_stego.exe dist\package\ >nul
powershell -NoProfile -Command "Compress-Archive -Path dist\package\* -DestinationPath dist\PQC_Stego_package.zip -Force"
echo Created dist\PQC_Stego_package.zip. Open it and check: no venv, no .dk files, limitations_note.md present.

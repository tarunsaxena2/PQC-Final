# Day 1 leftover: GUI screenshot set (Tarun)

Day 1 outputs in plan v7: folder, status sheet, issue log, GUI screenshot set, Windows / 3.14 notes.
Everything is done and pushed except the screenshot files: results\gui_shots\ is still empty.

## Do it with the tool (no manual capture)
The tool needs the merged four-tab GUI, so first copy code\*.py from this package into your repo (see the top-level README, step 2).
Repo root, venv active, close other windows on top of the GUI, do not touch mouse or keyboard while it runs.

    python docs\week1_week2\tools\capture_gui_shots.py tabs
    python docs\week1_week2\tools\capture_gui_shots.py benchmark
    dir results\gui_shots

Expected files: 01_log.png, 02_results.png, 03_plots.png, 04_keygen.png, 05_hide.png, 06_extract.png.
The benchmark mode runs a short benchmark (KEM trials 3, pipeline trials 2, pure-Python skipped) and writes results\gui_run.xlsx. It takes a few minutes.

## Check the pictures
Open each PNG. 02_results.png must show rows in both tables, 03_plots.png must show the four plots, 05_hide.png and 06_extract.png must show a green "Done" message.
If a picture is empty or cut, take it by hand: Win + Shift + S, then
    powershell -command "Add-Type -AssemblyName System.Windows.Forms; [Windows.Forms.Clipboard]::GetImage().Save('C:\Users\DELL\Desktop\Project\PQC-Final\results\gui_shots\NAME.png')"

## Commit
    echo gui_run.xlsx>> .gitignore
    git add .gitignore results\gui_shots
    git status
    git commit -m "W1D1: GUI screenshot set"
    git push

## Already done on Day 1 (nothing to repeat)
Folder structure, results\status_sheet.csv entry, results\issue_log.csv, results\day1_notes.md,
results\versions_day1.json, --selftest and --cli --quick run on Windows with Python 3.14, benchmark script in code\.

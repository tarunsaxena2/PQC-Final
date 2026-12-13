# Merge, export and audit (Week 4 Day 2 and Day 4)

## Merge (Day 2)
    python scripts\merge_report.py --src report\sections report\appendices notes docs\week3\day3 report --out report\export\report_full_draft.md
    type report\export\MISSING.md
    pandoc report\export\report_full_draft.md -o report\export\report.docx --toc --toc-depth=2
Pandoc is installed with `winget install JohnMacFarlane.Pandoc`. The DOCX from pandoc is a draft in a plain style: it is NOT the college format. Paste the sections into the college .doc template (cover, undertaking, certificate, acknowledgement, TOC, lists) or give pandoc the template: `--reference-doc college_template.docx`.

## Export checks (Day 4)
| # | Check | Done |
|---|---|---|
| 1 | Page numbers continuous; front matter in roman numerals if the format says so | |
| 2 | Every figure and table has a caption and a number; Figures 3.1, 3.5, 5.7 present | |
| 3 | Every figure and table matches the final design and the final workbook (re-run scripts\make_figures.py, tools\make_report_tables.py) | |
| 4 | Uday's cross-reference audit survived the export (Section, Equation, Table, Figure and [n] all resolve) | |
| 5 | All references cited: count the entries (36 + [37] + QKD part C entries) against the citations | |
| 6 | No [MISSING], ____ or [PLACEHOLDER] left: `findstr /n /c:"[MISSING" /c:"____" report\export\report_full_draft.md` | |
| 7 | Abstract 250 words or fewer; numbers from scripts\fill_abstract.py; [TAMPER_RESULT] filled from E8 / T6 | |
| 8 | PDF opens, fonts embedded, no broken images | |

## Numbers to keep consistent (from the settled-numbers note)
B_QKD 648.9 B (2,048 qubits, 2% QBER); capacity 51,660 B; container overhead 1,163 B = 2.25% (E8); timing machine Python 3.14.5, cryptography 50.0.2. Uday's notes\ch4_4_draft.md still says 51,652 B and 2.2%: ask him to change it.

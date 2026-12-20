"""Merge Day 4 results into one workbook (sheets: versions, E5.., E7, E9, E11)."""
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from e_common import RESULTS, versions

wb = Workbook()
ws = wb.active
ws.title = "versions"
ws.append(["item", "value"])
for k, v in versions().items():
    ws.append([k, v])

for csv_name, sheet in (("e5_summary.csv", "E5_summary"), ("e5_results.csv", "E5_trials"),
                        ("e7_results.csv", "E7"), ("e9_results.csv", "E9")):
    p = RESULTS / csv_name
    if not p.exists() or p.stat().st_size == 0:
        continue
    s = wb.create_sheet(sheet)
    with open(p, encoding="utf-8") as f:
        for row in csv.reader(f):
            s.append(row)
    for c in s[1]:
        c.font = Font(bold=True)

p = RESULTS / "e11_results.json"
if p.exists():
    d = json.loads(p.read_text(encoding="utf-8"))
    s = wb.create_sheet("E11")
    s.append(["item", "value"])
    for k, v in d.items():
        s.append([k, json.dumps(v) if isinstance(v, (dict, list)) else v])

note = Path(__file__).resolve().parent.parent / "docs" / "v8" / "e10_status.md"
if note.exists():
    s = wb.create_sheet("E10")
    s.append(["status"])
    s.append([note.read_text(encoding="utf-8").strip()])

for sheet in wb.worksheets:
    for col in sheet.columns:
        sheet.column_dimensions[col[0].column_letter].width = min(60, max(12, max(len(str(c.value or "")) for c in col) + 2))

out = RESULTS / "yatharth_results_v2.xlsx"
wb.save(out)
print("wrote", out)

import csv
import sys
from pathlib import Path

import openpyxl

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
skip = {"venv", ".git", "__pycache__"}
found = [p for p in root.rglob("*") if p.is_file() and "e8" in p.name.lower() and p.suffix.lower() in (".csv", ".xlsx", ".json")
         and not (set(p.parts) & skip)]
found += [p for p in root.rglob("final_results*.xlsx") if not (set(p.parts) & skip)]
for p in dict.fromkeys(found):
    print("\n=====", p)
    if p.suffix.lower() == ".csv":
        rows = list(csv.reader(p.open(encoding="utf-8-sig")))
        for r in rows[:8]:
            print("  ", r)
        print(f"   ({len(rows)} rows)")
    elif p.suffix.lower() == ".json":
        print(p.read_text(encoding="utf-8-sig")[:700])
    else:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        print("   sheets:", wb.sheetnames)
        for name in wb.sheetnames:
            if "e8" in name.lower() or "container" in name.lower() or name.lower() == "versions":
                print(f"   -- sheet {name}")
                for i, r in enumerate(wb[name].iter_rows(values_only=True)):
                    if i >= 10:
                        break
                    print("     ", [c for c in r if c is not None])
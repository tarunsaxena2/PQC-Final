import sys
from pathlib import Path

import openpyxl

p = Path(sys.argv[1] if len(sys.argv) > 1 else "results/v2/yatharth_results_v2.xlsx")
wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
print("sheets:", wb.sheetnames)
for name in ("versions", "E11", "E9", "E10"):
    if name not in wb.sheetnames:
        print(f"\n== {name}: sheet not found")
        continue
    rows = list(wb[name].iter_rows(values_only=True))
    print(f"\n== {name}: {len(rows)} rows")
    for r in rows[:15]:
        print("  ", [c for c in r if c is not None])
    flat = " ".join(str(c) for r in rows for c in r if c is not None)
    print("   mentions of PASS:", flat.upper().count("PASS"), "FAIL:", flat.upper().count("FAIL"), "SYNTHETIC/REFERENCE:", flat.upper().count("SYNTHETIC") + flat.upper().count("REFERENCE"))
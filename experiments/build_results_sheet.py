import csv
import importlib.metadata as md
import platform
import sys
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parent.parent
wb = Workbook()
wb.remove(wb.active)
for name, f in (("E3_ablation", "e3_ablation.csv"), ("E8_roundtrip", "e8_roundtrip.csv"),
                ("E8_container_proto", "e8_container_prototype.csv"), ("clips", "clip_info.csv")):
    p = ROOT / "results" / f
    if p.exists() and p.stat().st_size > 0:
        ws = wb.create_sheet(name)
        for row in csv.reader(p.open(encoding="utf-8")):
            ws.append(row)
ws = wb.create_sheet("versions")
ws.append(["item", "value"])
ws.append(["python", sys.version.split()[0]])
ws.append(["windows", platform.platform()])
for pkg in ("cryptography", "numpy", "scipy", "psutil", "openpyxl"):
    try:
        ws.append([pkg, md.version(pkg)])
    except md.PackageNotFoundError:
        ws.append([pkg, "not installed"])
try:
    import oqs
    ws.append(["liboqs", str(oqs.oqs_version())])
except Exception:
    ws.append(["liboqs", "not importable here"])
out = ROOT / "results" / "uday_results.xlsx"
wb.save(out)
print("saved", out)

r"""
inventory_workbook.py - list every sheet, column and chart of an .xlsx workbook.

Usage (cmd, venv active, from the repo root):
  python docs\week1_week2\tools\inventory_workbook.py results\quick_run.xlsx
  python docs\week1_week2\tools\inventory_workbook.py results\quick_run.xlsx results\workbook_inventory_actual.md

Prints Markdown. With a second argument it also writes the Markdown to that file.
No numbers from the sheets are copied, only the structure.
"""
import sys
from pathlib import Path

import openpyxl


def chart_title(ch):
    try:
        return "".join(run.t for p in ch.title.tx.rich.p for run in (p.r or []))
    except Exception:
        return "(no title)"


def inventory(path):
    wb = openpyxl.load_workbook(path)
    lines = ["# Workbook inventory: %s" % Path(path).name, ""]
    lines.append("| Sheet | Rows | Columns | Charts |")
    lines.append("|---|---|---|---|")
    for ws in wb.worksheets:
        lines.append("| %s | %d | %d | %d |" % (ws.title, ws.max_row, ws.max_column, len(ws._charts)))
    lines.append("")
    for ws in wb.worksheets:
        lines.append("## " + ws.title)
        first = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
        if first and all(isinstance(v, str) or v is None for v in first) and sum(v is not None for v in first) > 2:
            lines.append("Columns: " + ", ".join(str(v) for v in first if v is not None))
        else:
            lines.append("First cell: %s (title or free-form sheet, not a plain table)" % first[0])
        for ch in ws._charts:
            lines.append("- Chart (%s): %s" % (type(ch).__name__, chart_title(ch)))
        lines.append("")
    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    text = inventory(sys.argv[1])
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text, encoding="utf-8")
        print("\nWritten:", sys.argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main())

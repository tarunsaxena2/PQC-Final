r"""D4 - merge E1, E2, E4, E5, E6, E7, E8, E9 (E3/E10 if present) into results\v2\final_results_v2.xlsx (+ .json).

    python tools\make_workbook_v2.py
Reuses tools\merge_final_results.py. E2 and E8 come from results\v2 (the booked-window medians) when present; every
other source is the newest file the old merge would pick. Adds a Run_Info sheet: for every sheet its source file,
run date and whether the source is a v2 run, so claims that rest on a pre-v2 run can be flagged (scripts\claims_v2.py).
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import merge_final_results as M  # noqa: E402

V2 = Path("results") / "v2"


def _v2_json(prefix):
    hits = sorted((M.ROOT / V2).glob("%s_*.json" % prefix), key=lambda p: (p.stat().st_mtime, str(p)))
    return hits[-1] if hits else None


def run_date(sheet, path, merged):
    path = Path(path)
    if sheet == "KeyExchange":
        return str(json.loads(path.read_text(encoding="utf-8"))["meta"]["date"])[:10]
    if sheet == "Pipeline" and "v2_window" in json.loads(path.read_text(encoding="utf-8"))["meta"]:
        return json.loads(path.read_text(encoding="utf-8"))["meta"]["v2_window"]["date"]
    if path.suffix == ".json":
        return str(json.loads(path.read_text(encoding="utf-8"))["meta"]["date"])[:10]
    return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d") + " (file date)"


def build():
    orig = M.newest_json
    v2e2 = _v2_json("e2")
    M.newest_json = lambda prefix: v2e2 if (prefix == "e2" and v2e2) else orig(prefix)
    ext = [(s, (["results/v2/e8_median.csv"] if s == "E8_Container" and (M.ROOT / V2 / "e8_median.csv").is_file()
                else pats)) for s, pats in M.EXTERNAL]
    try:
        merged = M.build(ext_override=ext)
    finally:
        M.newest_json = orig
    info = []
    for s in merged["sources"]:
        p = M.ROOT / s["file"]
        info.append({"sheet": s["sheet"], "source": s["file"], "run_date": run_date(s["sheet"], p, merged),
                     "v2_run": Path(s["file"]).parts[:2] == ("results", "v2")})
    pipe_v2 = any(i["v2_run"] for i in info if i["sheet"] == "Pipeline")
    for i in info:
        if i["sheet"] == "Pipeline" and pipe_v2:       # the raw-trials sheet comes from the same file
            info.append({"sheet": "Pipeline_Raw_Trials", "source": i["source"], "run_date": i["run_date"], "v2_run": True})
            break
    merged["run_info"] = info
    return merged


def write(merged, path):
    from openpyxl import load_workbook
    from openpyxl.styles import Font
    M.write_xlsx(merged, path)
    wb = load_workbook(path)
    ws = wb.create_sheet("Run_Info", 1)
    ws.append(["sheet", "source file", "run date", "v2 run (booked window / after hardening)"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for i in merged["run_info"]:
        ws.append([i["sheet"], i["source"], i["run_date"], "yes" if i["v2_run"] else "NO - pre-v2 run"])
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 24
    ws.column_dimensions["D"].width = 44
    wb.save(path)


def main():
    merged = build()
    out = M.ROOT / V2
    out.mkdir(parents=True, exist_ok=True)
    write(merged, out / "final_results_v2.xlsx")
    (out / "final_results_v2.json").write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote results\\v2\\final_results_v2.xlsx and .json")
    for i in merged["run_info"]:
        print("  %-22s %-24s %s" % (i["sheet"], i["run_date"], "v2" if i["v2_run"] else "PRE-V2"))


if __name__ == "__main__":
    main()

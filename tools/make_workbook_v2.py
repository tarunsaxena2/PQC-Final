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


YATHARTH_XLSX = Path("results") / "v2" / "yatharth_results_v2.xlsx"


def add_sheets_from(path, src, prefix, note):
    """Copy every sheet of another workbook into the final workbook as <prefix><sheet>, and list each in Run_Info.

    Used for Yatharth's Day 4 workbook (E5 summary and trials, E7, E9, E10, E11, versions), whose shape is different
    from the E1/E2/E4 results, so merge_final_results cannot read it. Values are copied unchanged. Returns the
    sheet names added."""
    from copy import copy
    from openpyxl import load_workbook
    out, extra = load_workbook(path), load_workbook(src)
    run = out["Run_Info"]
    added = []
    for sh in extra.worksheets:
        name = (prefix + sh.title)[:31]
        if name in out.sheetnames:
            del out[name]
        dst = out.create_sheet(name)
        for row in sh.iter_rows():
            for c in row:
                n = dst.cell(row=c.row, column=c.column, value=c.value)
                if c.has_style:
                    n.font = copy(c.font)
        for k, d in sh.column_dimensions.items():
            dst.column_dimensions[k].width = d.width
        run.append([name, str(src.name) + " (sheet " + sh.title + ")", "see sheet 'versions'", note])
        added.append(name)
    out.save(path)
    return added


TOOL_DIR = Path("results") / "v2_tool"
TOOL_NOTE = ("yes (Day 5) - TOOL audio layer code/audio_layer/audio_v2.py via tools/layer_tool.py; stand-in header "
             "bytes, ECC off; capacity_B is the body limit under the 50 % policy, not total capacity")


def add_tool_sheets(path, folder, prefix="T_", note=TOOL_NOTE):
    """Add every CSV and JSON of results/v2_tool as <prefix><file name> sheets (values unchanged), listed in Run_Info."""
    import csv
    from openpyxl import load_workbook
    out = load_workbook(path)
    run = out["Run_Info"]
    added = []
    for f in sorted(Path(folder).glob("*")):
        if f.suffix not in (".csv", ".json"):
            continue
        name = (prefix + f.stem.replace("_results", "").replace("_tool", ""))[:31]
        if name in out.sheetnames:
            del out[name]
        ws = out.create_sheet(name)
        if f.suffix == ".csv":
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.reader(fh):
                    ws.append([_num(x) for x in r])
        else:
            for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                ws.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v])
        run.append([name, f.name, "see sheet", note])
        added.append(name)
    out.save(path)
    return added


def _num(x):
    try:
        return int(x)
    except ValueError:
        try:
            return float(x)
        except ValueError:
            return x


def main():
    merged = build()
    out = M.ROOT / V2
    out.mkdir(parents=True, exist_ok=True)
    write(merged, out / "final_results_v2.xlsx")
    if (M.ROOT / YATHARTH_XLSX).is_file():
        names = add_sheets_from(out / "final_results_v2.xlsx", M.ROOT / YATHARTH_XLSX, "Y_",
                                "yes (Day 4) - REFERENCE audio layer audio_v2_ref.py, not the tool's audio layer")
        print("added Yatharth sheets:", ", ".join(names))
    if (M.ROOT / TOOL_DIR).is_dir():
        print("added TOOL sheets:", ", ".join(add_tool_sheets(out / "final_results_v2.xlsx", M.ROOT / TOOL_DIR)))
    (out / "final_results_v2.json").write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote results\\v2\\final_results_v2.xlsx and .json")
    for i in merged["run_info"]:
        print("  %-22s %-24s %s" % (i["sheet"], i["run_date"], "v2" if i["v2_run"] else "PRE-V2"))


if __name__ == "__main__":
    main()

r"""Merge every result into results\final_results.xlsx and results\final_results.json (Week 3 Day 5).

    python tools\merge_final_results.py
Inputs: the newest real (not dry-run) e1_/e2_/e4_ JSON in results\vaibhav, plus the teammates' CSV results if present
(E3, E5, E6, E7, E8, E9; the newest file that matches each pattern, backup folders ignored). Every number in the
report must come from these two files. Keys named like secrets are refused. Sources are listed with a SHA-256.
"""
import csv
import glob
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from key_layer import benchlib as B  # noqa: E402

EXTERNAL = [
    ("E3_Ablation", ["results/**/e3*.csv"]),
    ("E5_Imperceptibility", ["results/**/e5_summary.csv"]),
    ("E6_StepSweep", ["results/**/e6_step_summary.csv"]),
    ("E7_Robustness", ["results/**/e7_summary.csv"]),
    ("E8_Container", ["results/**/e8*.csv"]),
    ("E9_Steganalysis", ["results/**/e9_results.csv"]),
]


def newest_json(prefix):
    hits = [p for p in glob.glob(str(ROOT / "results" / "vaibhav" / f"{prefix}_*.json"))]
    hits.sort(key=lambda p: (Path(p).stat().st_mtime, p))
    return Path(hits[-1]) if hits else None


def pick_csv(patterns):
    hits = []
    for pat in patterns:
        hits += [Path(p) for p in glob.glob(str(ROOT / pat), recursive=True)]
    hits = [p for p in hits if "backup" not in str(p).lower() and "rerun" not in str(p).lower()]
    hits.sort(key=lambda p: (p.stat().st_mtime, str(p)))
    return hits[-1] if hits else None


def read_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            row = {}
            for k, v in r.items():
                try:
                    row[k] = int(v)
                except (TypeError, ValueError):
                    try:
                        row[k] = float(v)
                    except (TypeError, ValueError):
                        row[k] = v
            rows.append(row)
    return rows


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def load_real(prefix):
    p = newest_json(prefix)
    if p is None:
        sys.exit(f"No real {prefix.upper()} result found in results\\vaibhav. Run the experiment first.")
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("meta", {}).get("dry_run"):
        sys.exit(f"{p} is a dry run, not data.")
    return p, d


def build(ext_override=None):
    p1, e1 = load_real("e1")
    p2, e2 = load_real("e2")
    p4, e4 = load_real("e4")
    sources = [("KeyExchange", p1, len(e1["kex"])), ("Pipeline", p2, len(e2["pipeline"])),
               ("QBER_Sweep", p4, len(e4["qber"]))]
    external = {}
    for sheet, pats in (ext_override if ext_override is not None else EXTERNAL):
        p = pick_csv(pats)
        if p:
            external[sheet] = read_csv(p)
            sources.append((sheet, p, len(external[sheet])))
    warnings = []
    for key in ("python", "liboqs_version", "cryptography", "numpy", "scipy", "psutil", "platform", "cpu"):
        vals = {str(d["meta"].get(key)) for d in (e1, e2, e4)}
        if len(vals) > 1:
            warnings.append(f"meta '{key}' differs between E1, E2 and E4: {sorted(vals)}")
    merged = {"meta": e1["meta"], "meta_e2": {"date": e2["meta"]["date"], "power_plan": e2["meta"]["power_plan"]},
              "meta_e4": {"date": e4["meta"]["date"], "power_plan": e4["meta"]["power_plan"]},
              "built": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "warnings": warnings,
              "sources": [{"sheet": s, "file": str(Path(p).relative_to(ROOT)), "sha256_16": sha(p), "rows": n}
                          for s, p, n in sources],
              "kex": e1["kex"], "pipeline": e2["pipeline"], "pipeline_raw": e2.get("pipeline_raw", []),
              "qber": e4["qber"], "external": external}
    B.validate_no_secrets(merged)
    return merged


def write_xlsx(merged, path):
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, LineChart, Reference
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["PQC (ML-KEM) hybrid audio steganography: final results"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(["built", merged["built"]])
    for k in B.META_KEYS + ["windows_version", "timing", "sk_bytes_note", "wrapper_note"]:
        if k in merged["meta"]:
            ws.append([k, str(merged["meta"][k])])
    ws.append(["E2 run", merged["meta_e2"]["date"]])
    ws.append(["E4 run", merged["meta_e4"]["date"]])
    ws.append([])
    ws.append(["Sheet", "Source file", "SHA-256 (first 16)", "Rows"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
    for s in merged["sources"]:
        ws.append([s["sheet"], s["file"], s["sha256_16"], s["rows"]])
    for w in merged["warnings"]:
        ws.append(["WARNING", w])
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 70

    def sheet(name, rows):
        if not rows:
            return None
        s = wb.create_sheet(name[:31])
        cols = list(rows[0].keys())
        for r in rows[1:]:
            for k in r:
                if k not in cols:
                    cols.append(k)
        s.append(cols)
        for c in s[1]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor="DDDDDD")
        for r in rows:
            s.append([r.get(k) for k in cols])
        s.freeze_panes = "A2"
        for i, k in enumerate(cols, 1):
            s.column_dimensions[get_column_letter(i)].width = max(10, min(34, len(str(k)) + 2))
        return s
    s = sheet("KeyExchange", merged["kex"])
    ch = BarChart()
    ch.title, ch.y_axis.title = "E1 total key-exchange time (ms)", "ms"
    col = list(merged["kex"][0].keys()).index("total_ms") + 1
    ch.add_data(Reference(s, min_col=col, min_row=1, max_row=len(merged["kex"]) + 1), titles_from_data=True)
    ch.set_categories(Reference(s, min_col=1, min_row=2, max_row=len(merged["kex"]) + 1))
    s.add_chart(ch, "X2")
    sheet("Pipeline", merged["pipeline"])
    sheet("Pipeline_Raw_Trials", merged["pipeline_raw"])
    s = sheet("QBER_Sweep", merged["qber"])
    lc = LineChart()
    lc.title, lc.y_axis.title, lc.x_axis.title = "E4 success rate vs QBER", "success rate", "QBER (%)"
    cols = list(merged["qber"][0].keys())
    lc.add_data(Reference(s, min_col=cols.index("success_rate") + 1, min_row=1, max_row=len(merged["qber"]) + 1),
                titles_from_data=True)
    lc.set_categories(Reference(s, min_col=1, min_row=2, max_row=len(merged["qber"]) + 1))
    s.add_chart(lc, "L2")
    for name, rows in merged["external"].items():
        sheet(name, rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main():
    merged = build()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    write_xlsx(merged, out / "final_results.xlsx")
    (out / "final_results.json").write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote results\\final_results.xlsx and results\\final_results.json")
    for s in merged["sources"]:
        print(f"  {s['sheet']:<22} {s['rows']:>4} rows  {s['file']}")
    for w in merged["warnings"]:
        print("WARNING:", w)


if __name__ == "__main__":
    main()

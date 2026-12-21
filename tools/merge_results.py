r"""
merge_results.py - merge per-experiment JSON files (E1, E2, E4 ...) into one workbook and one JSON.

Run from the repo root, venv active:
  python docs\week1_week2\tools\merge_results.py results\final_results.xlsx results\final_results.json results\e1_*.json results\e2_*.json results\e4_*.json

Each input file is a JSON like the ones written by pqc_stego_benchmark.py --json or by Vaibhav's runners
(see docs\e1_e4_json_format.md). The lists kex, pipeline_raw, pipeline, ablation and qber are joined.
Extra rows (more schemes, more QBER points) and extra keys are kept in the JSON and ignored by the workbook
unless the workbook has a column of that name. The QBER rows are sorted by qber_pct so the chart is a line.
meta comes from the first file; a Sources sheet lists every file with its machine and back-end, so numbers from
different machines can be told apart. Secrets are removed again before anything is written.
"""
import argparse
import json
import sys
from pathlib import Path

LISTS = ("kex", "pipeline_raw", "pipeline", "ablation", "qber")


def load(paths):
    parts = []
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8-sig"))  # utf-8-sig: a stray BOM does not break the merge
        if not isinstance(data, dict):
            raise ValueError("%s is not a JSON object" % p)
        parts.append((Path(p).name, data))
    return parts


def merge(parts):
    res = {k: [] for k in LISTS}
    res.update(meta={}, selftest="merged from %d file(s)" % len(parts), skipped=[])
    sources = []
    for name, d in parts:
        for k in LISTS:
            res[k].extend(d.get(k, []))
        res["skipped"].extend(d.get("skipped", []))
        if not res["meta"]:
            res["meta"] = dict(d.get("meta", {}))
        m = d.get("meta", {})
        sources.append(dict(file=name, experiments=", ".join(k for k in LISTS if d.get(k)),
                            platform=m.get("platform"), cpu=m.get("cpu"), python=m.get("python"),
                            liboqs=m.get("liboqs"), backend_filter=m.get("backend_filter"),
                            mem_mode=m.get("mem_mode"), date=m.get("date")))
    res["qber"].sort(key=lambda r: r.get("qber_pct", 0))
    res["meta"].setdefault("config", {})
    return res, sources


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_xlsx")
    ap.add_argument("out_json")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--code-dir", default="code")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.code_dir).resolve()))
    import openpyxl

    import pqc_stego_benchmark as B # type: ignore

    res, sources = merge(load(a.inputs))
    res = B.scrub(res)
    B.save_excel(res, a.out_xlsx)
    wb = openpyxl.load_workbook(a.out_xlsx)
    ws = wb.create_sheet("Sources")
    cols = ["file", "experiments", "platform", "cpu", "python", "liboqs", "backend_filter", "mem_mode", "date"]
    ws.append(cols)
    for s in sources:
        ws.append([s.get(c) for c in cols])
    wb.save(a.out_xlsx)
    Path(a.out_json).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print("merged %d file(s): kex %d, pipeline %d, qber %d rows -> %s, %s" % (
        len(sources), len(res["kex"]), len(res["pipeline"]), len(res["qber"]), a.out_xlsx, a.out_json))


if __name__ == "__main__":
    main()

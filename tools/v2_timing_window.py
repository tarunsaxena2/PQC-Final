r"""D3 - rerun E2 and E8 in a booked timing window and keep the MEDIAN of the repeats (Week 5).

    python tools\v2_timing_window.py --machine tarun-laptop --runs 3          (the real run, ~ as long as E2 x 3)
    python tools\v2_timing_window.py --machine tarun-laptop --median-only     (only recompute medians from results\v2\raw)
Before starting: close other apps, plug in the charger, set the power plan to High performance. The script checks all
three and REFUSES to start if one fails (--skip-preflight exists for a dry test only and is written into the output).
Each repeat runs the FULL harness E2 (no --trials shortcut unless you pass --trials) and experiments\e8_v2_container.py.
Raw output of every repeat is kept in results\v2\raw. Result: results\v2\e2_<machine>_<date>.json (median of timing
cells, everything else from repeat 1) and results\v2\e8_median.csv. Timing columns: t_*_ms, *_ms_mean, *_ms_sd, *_std_ms.
"""
import argparse
import csv
import json
import shutil
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "results" / "v2"
RAW = V2 / "raw"


def is_timing(key):
    return key.startswith("t_") or key.endswith("_ms") or "_ms_" in key or key.endswith("_std_ms")


def median_e2(docs):
    """docs: loaded E2 jsons (>= 1). Rows are matched by position; every timing number becomes the median."""
    if not docs:
        raise ValueError("no runs")
    out = json.loads(json.dumps(docs[0]))
    for sec in ("pipeline", "pipeline_raw"):
        rows = out.get(sec, [])
        for i, row in enumerate(rows):
            for k, v in list(row.items()):
                if not is_timing(k) or isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                vals = [d[sec][i][k] for d in docs if len(d.get(sec, [])) > i and isinstance(d[sec][i].get(k), (int, float))]
                if len(vals) != len(docs):
                    raise ValueError("runs are not comparable: row %d key %s" % (i, k))
                row[k] = statistics.median(vals)
    return out


def median_e8(tables):
    """tables: list of row lists (dicts). Rows matched on (cipher, level, payload_B)."""
    # rows are matched on every identifying column the CSV has; a CSV without clip / mode / signed (container-only E8) still works
    key = lambda r: tuple(r.get(c) for c in ("clip", "mode", "cipher", "signed", "level", "payload_B"))  # noqa: E731
    base = tables[0]
    result = []
    for r in base:
        same = [next((x for x in t if key(x) == key(r)), None) for t in tables]
        if any(s is None for s in same):
            raise ValueError("runs are not comparable for %s" % (key(r),))
        row = dict(r)
        for k, v in r.items():
            if is_timing(k) and isinstance(v, (int, float)) and not isinstance(v, bool):
                row[k] = statistics.median(float(s[k]) for s in same)
        result.append(row)
    return result


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        out = []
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
            out.append(row)
        return out


def write_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def preflight():
    """-> list of (check, ok, detail). Windows-only checks fail loudly elsewhere instead of passing silently."""
    res = []
    try:
        import psutil
        load = psutil.cpu_percent(interval=3)
        res.append(("CPU idle (other apps closed)", load < 15, "CPU load %.0f %% (must be under 15 %%)" % load))
        bat = psutil.sensors_battery()
        res.append(("Charger plugged in", bat is None or bool(bat.power_plugged),
                    "no battery (desktop)" if bat is None else "plugged in: %s" % bat.power_plugged))
    except ImportError:
        res.append(("psutil installed", False, "pip install psutil"))
    try:
        out = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, timeout=15).stdout
        ok = any(w in out.lower() for w in ("high performance", "ultimate performance", "hohe leistung"))
        res.append(("Power plan High performance", ok, out.strip() or "unknown"))
    except (OSError, subprocess.SubprocessError):
        res.append(("Power plan High performance", False, "powercfg not available (Windows only)"))
    return res


def run(cmd):
    print(">", " ".join(map(str, cmd)))
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT)
    if r.returncode != 0:
        sys.exit("FAILED (exit %d): %s" % (r.returncode, " ".join(map(str, cmd))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--machine", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--trials", type=int, default=0)
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--median-only", action="store_true")
    ap.add_argument("--skip-preflight", action="store_true")
    ap.add_argument("--resume", action="store_true",
                    help="keep raw files of repeats that already finished in results\\v2\\raw (same session, same machine state)")
    a = ap.parse_args(argv)
    if a.runs < 3 and not a.median_only:
        sys.exit("Use at least 3 repeats so that the median means something.")
    RAW.mkdir(parents=True, exist_ok=True)
    skipped = False
    if not a.median_only:
        checks = preflight()
        for name, ok, detail in checks:
            print("  [%s] %s - %s" % ("OK" if ok else "NO", name, detail))
        if not all(ok for _, ok, _ in checks):
            if not a.skip_preflight:
                sys.exit("Preflight failed. Fix the points marked NO and start again.")
            skipped = True
            print("WARNING: preflight skipped; this is written into the result and the run is NOT a booked-window run.")
        for i in range(1, a.runs + 1):
            m = "%s-r%d" % (a.machine, i)
            if not (a.resume and (RAW / ("e2_r%d.json" % i)).is_file()):
                cmd = [sys.executable, ROOT / "tools" / "harness.py", "--only", "E2", "--machine", m, "--backend",
                       a.backend, "--force"]
                if a.trials:
                    cmd += ["--trials", a.trials]
                run(cmd)
                newest = sorted((ROOT / "results" / "vaibhav").glob("e2_%s_*.json" % m), key=lambda p: p.stat().st_mtime)[-1]
                shutil.copy2(newest, RAW / ("e2_r%d.json" % i))
            if not (a.resume and (RAW / ("e8_r%d.csv" % i)).is_file()):
                run([sys.executable, ROOT / "experiments" / "e8_v2_container.py", "--out", RAW / ("e8_r%d.csv" % i)])
            if not (a.resume and (RAW / ("e8full_r%d.csv" % i)).is_file()):
                # end-to-end E8 on the real facade: real ML-DSA signing, hide / extract through the audio, failure cases
                run([sys.executable, ROOT / "experiments" / "e8_roundtrip_v2.py", "--out", RAW / ("e8full_r%d.csv" % i)])
    e2s = sorted(RAW.glob("e2_r*.json"))
    e8s = sorted(RAW.glob("e8_r*.csv"))
    if not e2s or not e8s:
        sys.exit("No raw runs in results\\v2\\raw.")
    docs = [json.loads(p.read_text(encoding="utf-8")) for p in e2s]
    med = median_e2(docs)
    med["meta"]["v2_window"] = {"runs": len(docs), "statistic": "median of repeats", "machine": a.machine,
                                "preflight_skipped": skipped, "raw_files": [p.name for p in e2s],
                                "date": datetime.now().strftime("%Y-%m-%d")}
    out = V2 / ("e2_%s_%s.json" % (a.machine, datetime.now().strftime("%Y%m%d")))
    out.write_text(json.dumps(med, indent=2) + "\n", encoding="utf-8")
    write_rows(V2 / "e8_median.csv", median_e8([read_rows(p) for p in e8s]))
    e8full = sorted(RAW.glob("e8full_r*.csv"))
    if e8full:
        write_rows(V2 / "e8_full_median.csv", median_e8([read_rows(p) for p in e8full]))
    print("wrote %s and %s (median of %d runs)" % (out.relative_to(ROOT), "results\\v2\\e8_median.csv", len(docs)))


if __name__ == "__main__":
    main()

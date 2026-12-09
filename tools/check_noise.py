r"""Flag noisy rows in E1 / E2 result files (run this after a real run, before using the numbers).

    python tools\check_noise.py results\vaibhav\e2_vaibhav-laptop_20261208.json
E2: a row is flagged if any trial is more than 1.5x the row's median, or the spread (sd / mean) is above 15%,
or its median is more than 1.5x the fastest scheme at the same payload size (a slowdown covering a whole row).
E1: a row is flagged if sd / mean is above 25% (BB84-sim and Hybrid rows vary by design: retries).
A flagged row means something else was using the machine. Re-run the experiment on a quiet machine.
Exit code 1 if anything is flagged.
"""
import glob
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

E2_CV, E2_OUTLIER, E1_CV, E2_CROSS = 0.15, 1.5, 0.25, 1.5


def check_e2(raw):
    groups = defaultdict(list)
    for r in raw:
        groups[(r["scheme"], r["payload_bytes"])].append(r["t_total_ms"])
    flags = []
    for (scheme, payload), vals in groups.items():
        med, mean = statistics.median(vals), statistics.fmean(vals)
        cv = statistics.pstdev(vals) / mean if mean else 0.0
        worst = max(vals) / med if med else 0.0
        if cv > E2_CV or worst > E2_OUTLIER:
            flags.append(f"E2 {scheme} {payload // 1024} KiB: mean {mean:.1f} ms, median {med:.1f} ms, "
                         f"max {max(vals):.1f} ms, spread {100 * cv:.0f}%")
    by_payload = defaultdict(dict)
    for (scheme, payload), vals in groups.items():
        by_payload[payload][scheme] = statistics.median(vals)
    for payload, meds in by_payload.items():
        fastest = min(meds.values())
        for scheme, med in meds.items():
            if fastest and med > E2_CROSS * fastest:
                flags.append(f"E2 {scheme} {payload // 1024} KiB: median {med:.1f} ms is {med / fastest:.1f}x the fastest "
                             f"scheme at this size ({fastest:.1f} ms): the whole row was slowed down")
    return flags, len(groups)


def check_e1(rows):
    flags = []
    for r in rows:
        if r["scheme"].startswith(("BB84", "Hybrid")):
            continue
        if r["total_ms"] and r["total_std_ms"] / r["total_ms"] > E1_CV:
            flags.append(f"E1 {r['scheme']} [{r['backend']}]: mean {r['total_ms']:.3f} ms, "
                         f"sd {r['total_std_ms']:.3f} ms ({100 * r['total_std_ms'] / r['total_ms']:.0f}%)")
    return flags, len(rows)


def expand(patterns):
    out = []
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        out += hits if hits else [pat]
    return out


def main(paths):
    flagged = 0
    for p in expand(paths):
        try:
            d = json.loads(Path(p).read_text(encoding="utf-8"))
        except FileNotFoundError:
            print(f"{p}: file not found. A real run has not produced it yet. "
                  f"Look with:  dir results\\vaibhav   (dry runs are in results\\vaibhav\\dry_run)")
            flagged += 1
            continue
        except (OSError, ValueError):
            print(f"{p}: cannot be read as a result file")
            flagged += 1
            continue
        if d.get("meta", {}).get("dry_run"):
            print(f"{p}: DRY RUN file, not data")
        if "pipeline_raw" in d:
            flags, n = check_e2(d["pipeline_raw"])
        elif "kex" in d:
            flags, n = check_e1(d["kex"])
        else:
            print(f"{p}: nothing to check (E4 times vary with retries)")
            continue
        print(f"{p}: {n} rows checked, {len(flags)} noisy")
        for f in flags:
            print("  NOISY", f)
        flagged += len(flags)
    print("OK: no noisy rows" if not flagged else "Re-run the flagged experiment on a quiet machine.")
    return 1 if flagged else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python tools\\check_noise.py <result.json> [...]")
    sys.exit(main(sys.argv[1:]))

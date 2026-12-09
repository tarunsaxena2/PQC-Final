"""E4 BB84 QBER sweep (Week 3 Day 2). Runs in one fresh process: run it from a new window.

    python tools/e4_qber_sweep.py --dry-run
    python tools/e4_qber_sweep.py --machine vaibhav-laptop
Output: results/vaibhav/e4_<machine>_<yyyymmdd>.json (Tarun's format: qber_pct, time_ms, sifted,
leaked, classical_bytes, sessions, success_rate, trials). 30+ trials per point.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from key_layer import benchlib as B  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--machine", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    trials = 3 if args.dry_run else args.trials
    if not args.dry_run and trials < 30:
        sys.exit("A real E4 run needs at least 30 trials per point (use --dry-run for fewer).")
    print(f"E4 BB84 QBER sweep {'(DRY RUN)' if args.dry_run else ''}  {datetime.now():%Y-%m-%d %H:%M:%S}")
    warns = B.preflight()
    for w in warns:
        print(f"PRE-FLIGHT WARNING: {w}")
    if warns and not args.dry_run and not args.force:
        sys.exit("Fix the warnings (or use --force) before a real run.")
    meta = B.collect_meta("simulation", args.dry_run)
    meta.update(qubits_per_session=B.E4_QUBITS, qber_points_pct=B.E4_POINTS_PCT, abort_qber=0.11, max_sessions=6)
    rows = B.run_qber_sweep(trials)
    folder = ROOT / "results" / "vaibhav" / ("dry_run" if args.dry_run else "")
    path = B.write_json(folder / f"e4_{B.machine_label(args.machine)}_{datetime.now():%Y%m%d}.json",
                        {"meta": meta, "qber": rows})
    print(f"\nSaved {path}")


if __name__ == "__main__":
    main()

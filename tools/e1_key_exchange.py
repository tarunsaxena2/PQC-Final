"""E1 key-exchange benchmark (Week 3 Day 1). One fresh python process per row.

Dry run (3 trials, writes to results/vaibhav/dry_run/, never counts as data):
    python tools/e1_key_exchange.py --dry-run
Real run, in the booked window on the frozen timing machine:
    python tools/e1_key_exchange.py --machine vaibhav-laptop
Output: results/vaibhav/e1_<machine>_<yyyymmdd>.json (Tarun's format) and the byte table
notes/vaibhav/week3/e1_byte_table.md. No secrets are written anywhere.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from key_layer import benchlib as B  # noqa: E402

MIN_TRIALS, MIN_TRIALS_PURE = 30, 10


def child(args):
    row = B.run_kex_row(args.scheme, args.backend, args.trials)
    B.validate_no_secrets(row)
    print("ROW:" + json.dumps(row))


def run_child(scheme, backend, trials):
    cmd = [sys.executable, str(Path(__file__).resolve()), "--child", "--scheme", scheme, "--backend", backend,
           "--trials", str(trials)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    for line in r.stdout.splitlines():
        if line.startswith("ROW:"):
            return json.loads(line[4:])
    raise RuntimeError(f"{scheme} [{backend}] failed: {(r.stderr or r.stdout).strip()[-400:]}")


def byte_table(rows):
    out = ["# E1 byte table", "",
           "| Scheme | Back-end | public key | ciphertext / wire total | B_PQC | B_QKD (classical) | mean total ms |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['scheme']} | {r['backend']} | {r['pk_bytes']} | {r['wire_bytes']} | {r['b_pqc_bytes']} | "
                   f"{r.get('b_qkd_bytes', '-')} | {r['total_ms']:.3f} |")
    out += ["", "wire total = public key + ciphertext for ML-KEM rows; classical traffic for BB84-sim;",
            "public key + ciphertext + classical traffic for the hybrid row. Only liboqs rows are headline results."]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--trials", type=int, default=MIN_TRIALS)
    ap.add_argument("--machine", default=None)
    ap.add_argument("--backends", default="all", help="all, or a comma list: liboqs,openssl,pure-python")
    ap.add_argument("--force", action="store_true", help="run even if the pre-flight check has warnings")
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--scheme")
    ap.add_argument("--backend")
    args = ap.parse_args()
    if args.child:
        return child(args)

    trials = 3 if args.dry_run else args.trials
    if not args.dry_run and trials < MIN_TRIALS:
        sys.exit(f"A real E1 run needs at least {MIN_TRIALS} trials (use --dry-run for fewer).")
    log_lines = []

    def log(s=""):
        print(s)
        log_lines.append(s)

    log(f"E1 key-exchange benchmark {'(DRY RUN)' if args.dry_run else ''}  {datetime.now():%Y-%m-%d %H:%M:%S}")
    warns = B.preflight()
    for w in warns:
        log(f"PRE-FLIGHT WARNING: {w}")
    if warns and not args.dry_run and not args.force:
        sys.exit("Fix the warnings (or use --force) before a real run. This is not a quiet timing machine.")
    if not warns:
        log("Pre-flight: clean.")
    wanted = None if args.backends == "all" else set(args.backends.split(","))
    meta = B.collect_meta(args.backends, args.dry_run)
    rows = []
    for scheme, backend in B.schemes_and_backends():
        if wanted and backend not in wanted and backend != "simulation" and "BB84" not in scheme:
            continue
        n = trials if (backend != "pure-python" or args.dry_run) else max(trials, MIN_TRIALS_PURE)
        row = run_child(scheme, backend, n)
        rows.append(row)
        log(f"  {scheme:30s} [{row['backend']:10s}] total {row['total_ms']:9.3f} ms  trials {row['trials']}  "
            f"proc delta {row['proc_delta_mib']} MiB ({row['proc_mem_kind']})")
    out = {"meta": meta, "kex": rows}
    machine = B.machine_label(args.machine)
    stamp = datetime.now().strftime("%Y%m%d")
    folder = ROOT / "results" / "vaibhav" / ("dry_run" if args.dry_run else "")
    path = B.write_json(folder / f"e1_{machine}_{stamp}.json", out)
    log(f"\nSaved {path}")
    if not args.dry_run:
        (ROOT / "notes" / "vaibhav" / "week3").mkdir(parents=True, exist_ok=True)
        (ROOT / "notes" / "vaibhav" / "week3" / "e1_byte_table.md").write_text(byte_table(rows), encoding="utf-8")
        log("Saved notes/vaibhav/week3/e1_byte_table.md")
    else:
        d = ROOT / "notes" / "vaibhav" / "week3"
        d.mkdir(parents=True, exist_ok=True)
        (d / "dry_run_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
        log("Saved notes/vaibhav/week3/dry_run_log.txt")


if __name__ == "__main__":
    main()

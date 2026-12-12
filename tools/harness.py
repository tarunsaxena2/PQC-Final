r"""Benchmark harness: runs the experiments, each in its own fresh Python process, then merges the results.

    python tools\harness.py --only E1,E2,E4 --dry-run          # quick check, never counts as data
    python tools\harness.py --only E1,E2,E4 --machine vaibhav-laptop --merge
    python tools\harness.py --list
Flags: --only (experiment IDs), --backend (auto, liboqs, openssl, pure-python), --trials, --machine, --dry-run,
--merge (build results\final_results.xlsx and .json afterwards), --force (skip the quiet-machine pre-flight).
E1, E2 and E4 run here. E3, E5 to E9 are run by their owners' scripts (listed by --list); their CSV results are
merged automatically if they exist. Run one experiment at a time on the quiet timing machine.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
OWNER_SCRIPTS = {"E3": r"experiments\e3_ablation.py (Uday)", "E5": r"scripts\e5_imperceptibility.py (Yatharth)",
                 "E6": r"scripts\e6_step_sweep.py (Yatharth)", "E7": r"scripts\e7_robustness.py (Yatharth)",
                 "E8": r"experiments\e8_roundtrip.py (Uday)", "E9": r"scripts\e9_steganalysis.py (Yatharth)"}
RUNNABLE = ("E1", "E2", "E4")


def parse_only(text):
    ids = [x.strip().upper() for x in text.split(",") if x.strip()]
    bad = [x for x in ids if x not in RUNNABLE and x not in OWNER_SCRIPTS]
    if bad:
        raise SystemExit(f"Unknown experiment ID(s): {', '.join(bad)}. Valid: E1 to E9.")
    return ids


def command_for(exp, args):
    py = sys.executable
    if exp == "E1":
        cmd = [py, str(TOOLS / "e1_key_exchange.py")]
        if args.backend != "auto":
            cmd += ["--backends", args.backend]
    elif exp == "E2":
        cmd = [py, str(TOOLS / "e2_pipeline.py"), "--backend", args.backend]
    else:
        cmd = [py, str(TOOLS / "e4_qber_sweep.py")]
    if args.dry_run:
        cmd.append("--dry-run")
    elif args.trials:
        cmd += ["--trials", str(args.trials)]
    if args.machine:
        cmd += ["--machine", args.machine]
    if args.force:
        cmd.append("--force")
    return cmd


def main(argv=None):
    ap = argparse.ArgumentParser(description="Benchmark harness (fresh process per experiment)")
    ap.add_argument("--only", default="E1,E2,E4")
    ap.add_argument("--backend", default="auto", choices=("auto", "liboqs", "openssl", "pure-python"))
    ap.add_argument("--trials", type=int, default=0, help="0 = each experiment's default (30)")
    ap.add_argument("--machine", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    if args.list:
        print("Run by this harness:", ", ".join(RUNNABLE))
        for k, v in OWNER_SCRIPTS.items():
            print(f"  {k}: run by its owner: {v}")
        return 0
    ids = parse_only(args.only)
    if args.merge and args.dry_run:
        raise SystemExit("--merge needs real runs: dry-run files are not data.")
    status = {}
    for exp in ids:
        if exp not in RUNNABLE:
            print(f"[{exp}] not run here: {OWNER_SCRIPTS[exp]}; its CSV is merged if it exists")
            status[exp] = "external"
            continue
        print(f"\n===== {exp} (fresh process) =====", flush=True)
        t = time.time()
        rc = subprocess.run(command_for(exp, args)).returncode
        status[exp] = "ok" if rc == 0 else f"FAILED (exit {rc})"
        print(f"[{exp}] {status[exp]} in {time.time() - t:.0f} s", flush=True)
        if rc != 0:
            break
    if args.merge and all(v in ("ok", "external") for v in status.values()):
        print("\n===== merge =====")
        rc = subprocess.run([sys.executable, str(TOOLS / "merge_final_results.py")]).returncode
        status["merge"] = "ok" if rc == 0 else f"FAILED (exit {rc})"
    print("\nSummary:", ", ".join(f"{k}: {v}" for k, v in status.items()))
    return 0 if all(v in ("ok", "external") for v in status.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

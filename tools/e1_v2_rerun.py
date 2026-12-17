"""E1 rerun for Week 5 (D4): key exchange on liboqs + ML-DSA sign / verify + key schedule v2, and the v2 byte table.

Dry run (3 trials, writes to results/vaibhav/dry_run/, never counts as data):
    python tools/e1_v2_rerun.py --dry-run
Real run, in the booked window on the frozen timing machine (High performance plan, plugged in):
    python tools/e1_v2_rerun.py --machine vaibhav-laptop
Table only (no timing; use after Uday's container v2 spec is frozen and container_v2_layout.json is updated):
    python tools/e1_v2_rerun.py --table-only

Output: results/vaibhav/v2/e1_v2_<machine>_<yyyymmdd>.json and report/tables/vaibhav_byte_table_v2.md.
Only liboqs rows are headline rows. No secrets are written anywhere. One fresh python process per row.
"""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "tools"))

from key_layer import benchlib as B  # noqa: E402
from key_layer import sender_auth as A  # noqa: E402
from key_layer import sizes_v2 as Z  # noqa: E402
from key_layer.keys_v2 import derive_keys_v2  # noqa: E402

MIN_TRIALS = 30
LAYOUT = ROOT / "notes" / "vaibhav" / "week5" / "container_v2_layout.json"
TABLE = ROOT / "report" / "tables" / "vaibhav_byte_table_v2.md"
SIG_MSG_LEN = 1127 + 12 + 32          # header + nonce + recipient hash: the size of the signed message


def child_sig(alg, trials, warmups=3):
    import oqs
    msg = bytes(range(256)) * 5
    kg, sg, vf = [], [], []
    for i in range(warmups + trials):
        t0 = time.perf_counter()
        with oqs.Signature(alg) as s:
            vk = s.generate_keypair()
            t1 = time.perf_counter()
            sig = s.sign(msg[:SIG_MSG_LEN])
            t2 = time.perf_counter()
        with oqs.Signature(alg) as v:
            ok = v.verify(msg[:SIG_MSG_LEN], sig, vk)
            t3 = time.perf_counter()
        if not ok:
            raise RuntimeError("signature check failed inside the benchmark")
        if i >= warmups:
            kg.append((t1 - t0) * 1e3); sg.append((t2 - t1) * 1e3); vf.append((t3 - t2) * 1e3)
    row = dict(alg=alg, keygen_ms=B.mean_std(kg)[0], sign_ms=B.mean_std(sg)[0], verify_ms=B.mean_std(vf)[0],
               sign_std_ms=B.mean_std(sg)[1], verify_std_ms=B.mean_std(vf)[1], vk_bytes=len(vk),
               sig_bytes=len(sig), trials=trials, backend="liboqs")
    print("ROW:" + json.dumps(row))


def child_keys(trials, warmups=3):
    ss = bytes(range(32))
    t = []
    for i in range(warmups + trials):
        t0 = time.perf_counter()
        derive_keys_v2(ss, level=768, mode="hybrid-x25519", aes_bits=256)
        if i >= warmups:
            t.append((time.perf_counter() - t0) * 1e3)
    m, sd = B.mean_std(t)
    print("ROW:" + json.dumps(dict(scheme="derive_keys_v2 (5 keys)", mean_ms=m, std_ms=sd, trials=trials)))


def run_child(*extra, timeout=900):
    cmd = [sys.executable, str(Path(__file__).resolve()), *extra]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    for line in r.stdout.splitlines():
        if line.startswith("ROW:"):
            return json.loads(line[4:])
    raise RuntimeError(f"child {extra} failed: {(r.stderr or r.stdout).strip()[-400:]}")


def machine_line(meta):
    return (f"Machine: {meta['cpu']}, {meta['cores_physical']} cores, {meta['ram_gib']} GiB; {meta['platform']}; "
            f"Python {meta['python']}; liboqs {meta['liboqs_version']}; cryptography {meta['cryptography']}; "
            f"power plan {meta['power_plan']}; run {meta['date']}.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--table-only", action="store_true")
    ap.add_argument("--trials", type=int, default=MIN_TRIALS)
    ap.add_argument("--machine", default=None)
    ap.add_argument("--force", action="store_true", help="run even if the pre-flight check has warnings")
    ap.add_argument("--child-sig", default=None)
    ap.add_argument("--child-keys", action="store_true")
    args = ap.parse_args()
    if args.child_sig:
        return child_sig(args.child_sig, args.trials)
    if args.child_keys:
        return child_keys(args.trials)

    layout = Z.load_layout(LAYOUT)
    if args.table_only:
        found = sorted((ROOT / "results" / "vaibhav" / "v2").glob("e1_v2_*.json"))
        rows = sigs = None
        line = ""
        if found:                                   # keep the timing sections of the newest real run
            d = json.loads(found[-1].read_text(encoding="utf-8"))
            rows, sigs, line = [k for k in d["kex"] if k["backend"] == "liboqs"], d["sig"], machine_line(d["meta"])
            print(f"Using the timings of {found[-1].name}")
        else:
            print("No real E1 v2 run found yet: the table has sizes only")
        TABLE.parent.mkdir(parents=True, exist_ok=True)
        TABLE.write_text(Z.byte_table_markdown(layout, rows, sigs, line), encoding="utf-8")
        print(f"Saved {TABLE}" + ("  (layout is still ASSUMED)" if layout.get("assumed") else ""))
        return

    trials = 3 if args.dry_run else args.trials
    if not args.dry_run and trials < MIN_TRIALS:
        sys.exit(f"A real E1 run needs at least {MIN_TRIALS} trials (use --dry-run for fewer).")
    if "liboqs" not in B.available_backends():
        sys.exit("liboqs is not importable: fix the liboqs build first. Headline numbers come only from liboqs.")
    warns = B.preflight()
    for w in warns:
        print("PRE-FLIGHT WARNING:", w)
    if warns and not args.dry_run and not args.force:
        sys.exit("Fix the warnings (or use --force) before a real run. This is not a quiet timing machine.")
    meta = B.collect_meta("liboqs", args.dry_run)
    meta["v2"] = True
    meta["preflight_warnings"] = warns
    meta["layout_assumed"] = bool(layout.get("assumed"))
    kex = []
    for scheme, backend in B.schemes_and_backends():
        if backend not in ("liboqs", "simulation"):
            continue                                              # Week 5 rerun is liboqs only
        row = None
        cmd = [sys.executable, str(ROOT / "tools" / "e1_key_exchange.py"), "--child", "--scheme", scheme,
               "--backend", backend, "--trials", str(trials)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        for line in r.stdout.splitlines():
            if line.startswith("ROW:"):
                row = json.loads(line[4:])
        if row is None:
            raise RuntimeError(f"{scheme} failed: {(r.stderr or r.stdout).strip()[-300:]}")
        kex.append(row)
        print(f"  {scheme:30s} [{row['backend']:10s}] total {row['total_ms']:9.3f} ms  trials {row['trials']}")
    sig = []
    for alg in A.SIG_ALGS:
        if A.available(alg):
            sig.append(run_child("--child-sig", alg, "--trials", str(trials)))
            r = sig[-1]
            print(f"  {alg:12s} sign {r['sign_ms']:8.3f} ms  verify {r['verify_ms']:8.3f} ms  signature {r['sig_bytes']} B")
    keys = run_child("--child-keys", "--trials", str(trials))
    print(f"  {keys['scheme']}: {keys['mean_ms']:.4f} ms")
    out = {"meta": meta, "kex": kex, "sig": sig, "keys_v2": keys}
    machine = B.machine_label(args.machine)
    stamp = datetime.now().strftime("%Y%m%d")
    folder = ROOT / "results" / "vaibhav" / ("dry_run" if args.dry_run else "v2")
    path = B.write_json(folder / f"e1_v2_{machine}_{stamp}.json", out)
    print(f"\nSaved {path}")
    if not args.dry_run:
        line = machine_line(meta)
        TABLE.parent.mkdir(parents=True, exist_ok=True)
        TABLE.write_text(Z.byte_table_markdown(layout, [k for k in kex if k["backend"] == "liboqs"], sig, line), encoding="utf-8")
        print(f"Saved {TABLE}")


if __name__ == "__main__":
    main()

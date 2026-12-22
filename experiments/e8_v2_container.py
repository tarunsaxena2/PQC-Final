r"""E8 for container v2: pack and unpack time and byte overhead of the container alone (Week 5, D3).

    python experiments\e8_v2_container.py --out results\v2\raw\e8_r1.csv        (called by tools\v2_timing_window.py)

What it measures: container_v2.pack_v2 (AES-256-GCM seal + key-blob mask) and read_blob + open_sealed + finalize, with
random stand-in key material. It does NOT measure the audio layer (that is E2), ML-KEM (E1) or ML-DSA signing (E1 ML-DSA rows).
"signed" rows carry a constant 3309-byte stand-in field of the size of an ML-DSA-65 signature, so they show the byte cost and
the GCM cost of a signature-sized field, not signing or verification time. No keys, secrets or payloads are written.
Every row is checked: unpack must return the payload exactly (otherwise the script stops with an error).
The old file experiments\e8_roundtrip.py belongs to container v1 and needs adapter.py stubs that were never filled in.
"""
import argparse
import csv
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import container_v2 as v2  # noqa: E402
from key_layer.sizes_v2 import CAPACITY_20S_BYTES as CAP  # noqa: E402

SIZES = [1024 * k for k in (1, 4, 8, 16, 32)]
LEVELS = (2, 3)
SIG_STAND_IN = 3309
LABELS = {False: "GCM v2 unsigned", True: "GCM v2 + 3309 B stand-in signature field"}


def run(signed, level, n, trials, warmup):
    ek, k_aes = os.urandom(1184), os.urandom(32)
    kem_ct, payload = os.urandom(v2.CT_LEN[level]), os.urandom(n)
    fake = os.urandom(SIG_STAND_IN)
    signer = (lambda msg: fake) if signed else None
    tp, tu = [], []
    for i in range(warmup + trials):
        t0 = time.perf_counter()
        wire, sealed = v2.pack_v2(payload, k_aes, level, v2.MODE_PQC, kem_ct, ek, signer=signer)
        t1 = time.perf_counter()
        blob = v2.read_blob(wire, ek, level, 10 ** 7)
        opened = v2.open_sealed(sealed, k_aes, blob, v2.MODE_PQC)
        res = v2.finalize(opened, blob, ek, None, False)
        t2 = time.perf_counter()
        if res.payload != payload:
            raise SystemExit("round trip failed for %s level %d payload %d" % (LABELS[signed], level, n))
        if i >= warmup:
            tp.append((t1 - t0) * 1e3)
            tu.append((t2 - t1) * 1e3)
    overhead = len(wire) + len(sealed) - n
    return {"cipher": LABELS[signed], "level": level, "payload_B": n, "header_B": len(wire), "body_B": len(sealed),
            "overhead_B": overhead, "overhead_pct_of_capacity": round(100 * overhead / CAP, 2),
            "pack_ms_mean": round(statistics.mean(tp), 4), "pack_ms_sd": round(statistics.stdev(tp), 4),
            "unpack_ms_mean": round(statistics.mean(tu), 4), "unpack_ms_sd": round(statistics.stdev(tu), 4)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "results" / "e8_container_v2.csv"))
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--warmup", type=int, default=3)
    a = ap.parse_args(argv)
    rows = [run(s, lv, n, a.trials, a.warmup) for s in (False, True) for lv in LEVELS for n in SIZES]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print("%-42s L%d %6d B  overhead %5d B (%s %%)  pack %.4f ms  unpack %.4f ms" % (
            r["cipher"], r["level"], r["payload_B"], r["overhead_B"], r["overhead_pct_of_capacity"],
            r["pack_ms_mean"], r["unpack_ms_mean"]))
    print("written", out)


if __name__ == "__main__":
    main()

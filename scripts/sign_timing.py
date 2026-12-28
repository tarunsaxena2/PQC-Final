"""Time ML-DSA-65 key generation, signing and verification (the part E8 leaves out).

E8 (experiments/e8_v2_container.py) times container v2 pack/unpack with a 3,309 B stand-in signature field, so the cost of a real
signature is missing. This script measures it with liboqs, using a message of the size the container signs (header + nonce +
receiver public key, about 1.2 KB).

Run it in the booked timing window on the project machine (charger, High performance, quiet CPU), then add the result to the report.
Numbers from any other computer are NOT headline numbers.

    python scripts\\sign_timing.py            (200 repeats)
    python scripts\\sign_timing.py --n 500 --out results\\v2\\sign_timing_dell.csv
"""
import argparse
import csv
import datetime
import os
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

from key_layer import sender_auth as SA  # noqa: E402


def stats(v):
    v = sorted(v)
    return {"median_ms": statistics.median(v), "mean_ms": statistics.fmean(v), "sd_ms": statistics.pstdev(v),
            "min_ms": v[0], "max_ms": v[-1]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=200, help="repeats (default 200)")
    ap.add_argument("--message-bytes", type=int, default=1300, help="size of the signed message (default 1300)")
    ap.add_argument("--out", default=None, help="CSV file to write (default results/v2/sign_timing_<machine>_<date>.csv)")
    a = ap.parse_args()
    if not SA.available():
        print("ML-DSA-65 is not available (liboqs not loaded). Nothing to time.")
        return 2
    import tempfile
    msg = os.urandom(a.message_bytes)
    kg, sg, vf = [], [], []
    with tempfile.TemporaryDirectory() as d:
        for i in range(a.n):
            t = time.perf_counter()
            info = SA.generate_sender_keys(Path(d) / str(i), "timing-passphrase-1", log2n=10)    # light scrypt: we time ML-DSA
            kg.append((time.perf_counter() - t) * 1e3)
        alg, sk = SA.load_signing_key(info["sk_path"], "timing-passphrase-1")
        _, vk = SA.load_verification_key(info["vk_path"])
        sk, vk = bytes(sk), bytes(vk)
        for _ in range(a.n):
            t = time.perf_counter(); sig = SA.sign_message(sk, alg, msg); sg.append((time.perf_counter() - t) * 1e3)
        for _ in range(a.n):
            t = time.perf_counter(); ok = SA.verify_message(vk, alg, msg, sig); vf.append((time.perf_counter() - t) * 1e3)
            assert ok
    machine = platform.node() or "machine"
    day = datetime.date.today().strftime("%Y%m%d")
    out = Path(a.out) if a.out else ROOT / "results" / "v2" / ("sign_timing_%s_%s.csv" % (machine.lower().replace(" ", "-"), day))
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = [("keygen + save key files (scrypt log2n=10)", kg), ("sign", sg), ("verify", vf)]
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["operation", "n", "message_B", "signature_B", "median_ms", "mean_ms", "sd_ms", "min_ms", "max_ms",
                    "machine", "python", "date"])
        for name, v in rows:
            s = stats(v)
            w.writerow([name, a.n, a.message_bytes, len(sig), "%.4f" % s["median_ms"], "%.4f" % s["mean_ms"], "%.4f" % s["sd_ms"],
                        "%.4f" % s["min_ms"], "%.4f" % s["max_ms"], machine, platform.python_version(), day])
            print("%-42s median %8.3f ms   mean %8.3f   sd %7.3f" % (name, s["median_ms"], s["mean_ms"], s["sd_ms"]))
    print("signature %d B, %s. Written: %s" % (len(sig), alg, out))
    print("Report these only if the run was made in the booked window on the project machine.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

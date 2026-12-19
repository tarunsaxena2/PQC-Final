"""E11 "magic must fail": can a scanner find the old fixed header magic in a stego file?

The scanner knows nothing but the old v1 magic b"PQCS". It reads the embedded bit stream of a stego WAV at the
FIXED positions (the way v1 stored its header) and also at every one of the 8 bit offsets of the whole sequential
stream, and looks for the magic. Expected: v1-style stego -> FOUND (control, proves the scan works);
v2 stego (keyed header position, container v2 without magic) -> NOT FOUND.

    python scripts\\e11_magic_scan.py                    (self-contained, synthetic carrier)
    python scripts\\e11_magic_scan.py --carrier audio\\carriers\\music1.wav --out results\\v2\\e11_magic.csv
Exit code 0 when the control is found and every v2 file is clean, 1 otherwise.
"""
import argparse
import csv
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
from audio_layer import audio_core as A, audio_v2 as V  # noqa: E402

MAGIC = b"PQCS"


def scan(stego, scan_bytes=4096):
    """-> (found_at_fixed_start, found_anywhere_in_first_scan_bytes)"""
    n = min(scan_bytes, A.capacity(stego))
    raw = A.extract_header(stego, n)
    fixed = raw[:len(MAGIC)] == MAGIC
    bits = np.unpackbits(np.frombuffer(raw, dtype=np.uint8))
    anywhere = False
    for off in range(8):
        b = np.packbits(bits[off:off + (len(bits) - off) // 8 * 8]).tobytes()
        if MAGIC in b:
            anywhere = True
    return fixed, anywhere


def synthetic(sec=20, rate=44100):
    t = np.arange(rate * sec)
    return (6000 * np.sin(t / 7.0) + np.random.default_rng(3).normal(0, 300, t.size)).astype(np.int16)


def run(clip, label):
    rows = []
    body = os.urandom(2000)
    v1 = A.embed_all(clip, MAGIC + os.urandom(1000), body, os.urandom(16))
    rows.append(("v1-style header with magic (control)", *scan(v1), "FOUND expected"))
    seed = V.header_seed(os.urandom(1184))
    v2 = V.embed_all_v2(clip, os.urandom(1163), body, os.urandom(16), seed)
    rows.append(("v2 keyed header, no magic", *scan(v2), "NOT FOUND expected"))
    v2m = V.embed_all_v2(clip, MAGIC + os.urandom(1000), body, os.urandom(16), seed)
    rows.append(("v2 keyed header even if the bytes held the magic", *scan(v2m), "NOT FOUND expected"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--carrier", default=None, help="mono 16-bit WAV (default: synthetic 20 s)")
    ap.add_argument("--out", default=None, help="CSV result file")
    a = ap.parse_args(argv)
    if a.carrier:
        from scipy.io import wavfile
        _, clip = wavfile.read(a.carrier)
        V.validate_clip(clip)
    else:
        clip = synthetic()
    rows = run(clip, a.carrier or "synthetic")
    ok = True
    print("%-52s %-16s %-16s %s" % ("case", "magic at start", "magic anywhere", "expected"))
    for case, fixed, anywhere, exp in rows:
        found = fixed or anywhere
        good = found if exp.startswith("FOUND") else not found
        ok &= good
        print("%-52s %-16s %-16s %s  %s" % (case, fixed, anywhere, exp, "OK" if good else "FAIL"))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        with open(a.out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["case", "magic_at_start", "magic_anywhere", "expected"])
            w.writerows(rows)
    print("E11:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

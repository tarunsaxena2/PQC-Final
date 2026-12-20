"""E11: scan keyless raw bits of v2 stego files for a fixed magic or fixed header bytes."""
import argparse
import sys

import numpy as np
from scipy.fft import dct
from e_common import *

ap = argparse.ArgumentParser()
ap.add_argument("--files", type=int, default=20)
ap.add_argument("--magic", action="append", default=[], help="extra magic string to search (use your real v1 magic)")
ap.add_argument("--scan-bytes", type=int, default=256)
args = ap.parse_args()

MAGICS = [b"PQCS", b"PQC1", b"STEG", b"QSTG", b"PQC-STEGO"] + [m.encode() for m in args.magic]


def raw_bytes_stream(x):
    """Keyless QIM read of every data-region frame (frame 1 onward) -> packed bytes at 8 bit alignments."""
    f = len(x) // N
    c = dct(x[: f * N].reshape(f, N).astype(np.float64), axis=1, norm="ortho")[1:, BAND_LO: BAND_LO + BPF]
    d0 = np.abs(c - np.round(c / STEP) * STEP)
    d1 = np.abs(c - (np.round((c - STEP / 2) / STEP) * STEP + STEP / 2))
    return (d1 < d0).astype(np.uint8).ravel()


def find_magic(bits, patterns):
    hits = []
    for shift in range(8):
        data = np.packbits(bits[shift:]).tobytes()
        for p in patterns:
            if p in data:
                hits.append((p.decode(errors="replace"), shift))
    return hits


def constant_positions(streams, nbytes):
    arr = np.array([np.frombuffer(np.packbits(s).tobytes()[:nbytes], dtype=np.uint8) for s in streams])
    return [int(i) for i in np.flatnonzero((arr == arr[0]).all(axis=0))]


clips, source, _ = load_clips()
name, cover = clips[0]
print(f"E11 | {source} | clip {name} | {args.files} files | layer: {LAYER}")

streams, file_hits = [], []
for i in range(args.files):
    rng = np.random.default_rng(9000 + i)
    cap = capacity_bytes(len(cover))
    payload, ss = rng.bytes(min(1000, cap)), rng.bytes(32)
    stego = embed(cover, payload, ss)
    bits = raw_bytes_stream(stego)
    streams.append(bits)
    hits = find_magic(bits, MAGICS)
    raw_file_bytes = stego.astype("<i2").tobytes()
    hits += [(p.decode(errors="replace") + " (raw sample bytes)", 0) for p in MAGICS if p in raw_file_bytes]
    file_hits.append(hits)

n_hit_files = sum(1 for h in file_hits if h)
const_pos = constant_positions(streams, args.scan_bytes)

# positive control: streams with a fixed 4-byte magic must be flagged by the same scanner
ctrl = []
for i in range(args.files):
    r = np.random.default_rng(i)
    b = bytearray(r.bytes(args.scan_bytes))
    b[:4] = b"PQCS"
    ctrl.append(np.unpackbits(np.frombuffer(bytes(b), dtype=np.uint8)))
ctrl_hits = sum(1 for s in ctrl if find_magic(s, MAGICS))
ctrl_const = constant_positions(ctrl, args.scan_bytes)
control_ok = ctrl_hits == args.files and len(ctrl_const) >= 4

passed = n_hit_files == 0 and len(const_pos) == 0 and control_ok
result = {
    "layer": LAYER, "source": source, "files": args.files, "patterns_searched": [m.decode() for m in MAGICS],
    "files_with_magic_hit": n_hit_files, "constant_byte_positions_in_first_bytes": const_pos,
    "scanned_bytes": args.scan_bytes,
    "positive_control": {"files_flagged": ctrl_hits, "constant_positions": ctrl_const, "scanner_works": control_ok},
    "E11_PASS": passed,
}
write_json("e11_results.json", result)
print(f"files with a magic hit        : {n_hit_files}/{args.files}   (want 0)")
print(f"constant byte positions       : {const_pos}   (want empty)")
print(f"positive control flagged      : {ctrl_hits}/{args.files}, constant positions {len(ctrl_const)}   (scanner must work)")
print("E11 RESULT:", "PASS - no fixed magic or header pattern found" if passed else "FAIL - investigate")
print("Limits: this searches for the listed patterns and for any fixed bytes. It does not prove that no")
print("statistical detector exists (see E9).")
sys.exit(0 if passed else 1)

"""E11 for the TOOL layer: keyless scan for a fixed magic; positive control = v1 fixed-position header."""
import os
os.environ["LAYER_SEL"] = "tool"
import argparse
import sys

import numpy as np

from e_common import load_clips, write_json, LAYER
import layer_tool as LT
from audio_layer import audio_core as A
from audio_layer import audio_v2 as V2

ap = argparse.ArgumentParser()
ap.add_argument("--files", type=int, default=20)
ap.add_argument("--magic", default="PQCS", help="use the real v1 magic here (at least 4 bytes)")
ap.add_argument("--scan-bytes", type=int, default=256)
args = ap.parse_args()
magic = args.magic.encode()
assert len(magic) >= 4, "magic must be at least 4 bytes (shorter patterns give chance hits)"


def find_magic(bits):
    return [s for s in range(8) if magic in np.packbits(bits[s:]).tobytes()]


clips, source, _ = load_clips()
res = {"files": 0, "skipped": 0, "blind_fixed_region": 0, "blind_whole_stream": 0, "wrong_ek": 0,
       "informed_ek": 0, "control_v1_flagged": 0}
frac_old = []
for i in range(args.files):
    name, cover = clips[i % len(clips)]
    rng = np.random.default_rng(7000 + i)
    ss = rng.bytes(32)
    k_perm, seed, _ = LT._keys(ss)
    header = magic + rng.bytes(LT.HEADER_LEN - len(magic))
    body = rng.bytes(2000)
    try:
        s2 = V2.embed_all_v2(cover, header, body, k_perm, seed)
        s1 = A.embed_header(cover, header)
    except Exception:
        res["skipped"] += 1
        continue
    res["files"] += 1
    F = len(s2) // A.FRAME
    fixed = A._read(s2, np.arange(8 * args.scan_bytes), A.DELTA)
    whole = A._read(s2, np.arange(F * A.BAND), A.DELTA)
    res["blind_fixed_region"] += bool(find_magic(fixed))
    res["blind_whole_stream"] += bool(find_magic(whole))
    res["informed_ek"] += V2.extract_header_v2(s2, LT.HEADER_LEN, seed)[:len(magic)] == magic
    res["wrong_ek"] += V2.extract_header_v2(s2, LT.HEADER_LEN, V2.header_seed(rng.bytes(1184)))[:len(magic)] == magic
    res["control_v1_flagged"] += bool(find_magic(A._read(s1, np.arange(8 * args.scan_bytes), A.DELTA)))
    frac_old.append(float(np.mean(V2.header_positions(F, seed, LT.HEADER_LEN) < 8 * LT.HEADER_LEN)))

n = res["files"]
passed = (n > 0 and res["blind_fixed_region"] == 0 and res["blind_whole_stream"] == 0 and res["wrong_ek"] == 0
          and res["control_v1_flagged"] == n and res["informed_ek"] == n)
out = {"layer": LAYER, "source": source, "magic": args.magic, **res,
       "header_bits_inside_old_fixed_region_mean": round(float(np.mean(frac_old)), 4) if frac_old else None,
       "E11_TOOL_PASS": passed,
       "limits": ["header is a known magic + random bytes, not the real key-blob format",
                  "seed comes from the public receiver key: an observer who knows ek can find the header (informed_ek)",
                  "a magic-free scan does not prove no statistical detector exists (see E9)"]}
write_json("e11_tool_results.json", out)
print(f"files {n} (skipped {res['skipped']})")
print(f"blind scan, old fixed region   : {res['blind_fixed_region']}/{n} files with the magic   (want 0)")
print(f"blind scan, whole stream       : {res['blind_whole_stream']}/{n}                         (want 0)")
print(f"wrong receiver key             : {res['wrong_ek']}/{n}                         (want 0)")
print(f"positive control (v1 layout)   : {res['control_v1_flagged']}/{n} flagged                (want {n})")
print(f"informed observer (right ek)   : {res['informed_ek']}/{n} read the magic         (expected {n}: a limit, not a bug)")
print(f"header bits inside old region  : {out['header_bits_inside_old_fixed_region_mean']} (about region/total if scattered)")
print("E11 (tool layer):", "PASS" if passed else "FAIL - investigate")
sys.exit(0 if passed else 1)

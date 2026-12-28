"""Measure container v2 overhead from the code in a given folder. Usage: python confirm_overhead_v2.py PATH_TO_CODE_FOLDER"""
import os
import sys
from pathlib import Path

code = Path(sys.argv[1] if len(sys.argv) > 1 else "code").resolve()
sys.path.insert(0, str(code))
import container_v2 as v2

print("module:", v2.__file__)
signer = lambda size: (lambda msg: b"\x01" * size)           # stand-in: only the length matters for overhead
combos = [(1, v2.MODE_PQC), (2, v2.MODE_PQC), (3, v2.MODE_PQC), (2, v2.MODE_HYBRID_QKDSIM), (2, v2.MODE_HYBRID_X25519)]
sigs = [("unsigned", None, 0), ("ML-DSA-44", signer(2420), 2420), ("ML-DSA-65", signer(3309), 3309), ("ML-DSA-87", signer(4627), 4627)]
bad = 0
print(f"{'level':>5} {'mode':>5} {'signature':>10} {'blob B':>7} {'sealed-payload B':>17} {'overhead B':>11} {'formula':>8}")
for level, mode in combos:
    for name, sg, size in sigs:
        seen = set()
        for n in (0, 1, 1000, 50000):
            slot = os.urandom(32) if mode == v2.MODE_HYBRID_X25519 else None
            wire, sealed = v2.pack_v2(os.urandom(n), os.urandom(32), level, mode, os.urandom(v2.CT_LEN[level]),
                                      os.urandom(1184), slot32=slot, signer=sg)
            seen.add(len(wire) + len(sealed) - n)
        ov = seen.pop() if len(seen) == 1 else None
        formula = v2.CT_LEN[level] + 74 + size
        bad += ov != formula
        print(f"{level:>5} {mode:>5} {name:>10} {len(wire):>7} {len(sealed) - 0:>17} {str(ov):>11} {formula:>8} {'ok' if ov == formula else 'DIFF'}")
print("all overheads match CT + 74 + sig_len and do not depend on the payload size" if not bad else f"{bad} difference(s)")
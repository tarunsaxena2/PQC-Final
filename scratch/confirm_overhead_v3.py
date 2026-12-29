"""Measure container v3 overhead from the code in a folder. Usage: python confirm_overhead_v3.py PATH_TO_CODE_FOLDER"""
import os
import sys
from pathlib import Path

code = Path(sys.argv[1] if len(sys.argv) > 1 else "code").resolve()
sys.path.insert(0, str(code))
import container_v3 as v3

print("module:", v3.__file__)
sg = lambda size: (lambda msg: b"\x01" * size)
combos = [(1, v3.MODE_PQC), (2, v3.MODE_PQC), (3, v3.MODE_PQC), (2, v3.MODE_HYBRID_QKDSIM), (2, v3.MODE_HYBRID_X25519)]
sigs = [("unsigned", None, 0), ("ML-DSA-44", sg(2420), 2420), ("ML-DSA-65", sg(3309), 3309), ("ML-DSA-87", sg(4627), 4627)]
bad = 0
print(f"{'level':>5} {'mode':>5} {'signature':>10} {'overhead B':>11} {'formula':>8}")
for level, mode in combos:
    for name, signer, size in sigs:
        seen = set()
        for n in (0, 1, 1000, 50000):
            slot = os.urandom(32) if mode == v3.MODE_HYBRID_X25519 else None
            wire, sealed = v3.pack_v3(os.urandom(n), os.urandom(32), level, mode, os.urandom(v3.CT_LEN[level]),
                                      os.urandom(1184), slot32=slot, signer=signer)
            seen.add(len(wire) + len(sealed) - n)
        ov = seen.pop() if len(seen) == 1 else None
        formula = v3.CT_LEN[level] + 98 + size
        bad += ov != formula
        print(f"{level:>5} {mode:>5} {name:>10} {str(ov):>11} {formula:>8} {'ok' if ov == formula else 'DIFF'}")
print("all overheads match CT + 98 + sig_len for every payload size" if not bad else f"{bad} difference(s)")
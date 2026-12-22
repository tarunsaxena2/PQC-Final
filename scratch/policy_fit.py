import argparse

CT, SLOT, LEN, NONCE, TAG, PT = 1088, 32, 4, 12, 16, 10          # level 2 (ML-KEM-768)
SIGS = {"unsigned": 0, "ML-DSA-44": 2420, "ML-DSA-65": 3309, "ML-DSA-87": 4627}
ap = argparse.ArgumentParser()
ap.add_argument("--capacity", type=float, default=51660, help="capacity of the shipped layer for the clip, in bytes")
ap.add_argument("--fraction", type=float, default=0.30)
ap.add_argument("--ecc", type=float, default=0.0, help="parity expansion: 0.0669 for 16 parity bytes per 239, 0.1435 for 32 per 223")
ap.add_argument("--cap-bytes", type=float, help="a cap someone quoted (for example 3866): prints the capacity it implies")
ap.add_argument("--want-payload", type=int, default=1000)
a = ap.parse_args()
if a.cap_bytes:
    print(f"a cap of {a.cap_bytes:.0f} B at fraction {a.fraction} implies a capacity of {a.cap_bytes / a.fraction:.0f} B "
          f"({a.cap_bytes / a.fraction / 51660:.3f} of 51,660 B)\n")
base = CT + SLOT + LEN + NONCE + PT + TAG                     # 1162 B unsigned
budget = a.fraction * a.capacity
print(f"capacity {a.capacity:.0f} B, fraction {a.fraction}, ecc {a.ecc}: budget {budget:.0f} B")
print(f"{'signature':10s} {'overhead':>9s} {'room: cap counts container':>27s} {'room: cap counts stored (ecc)':>30s} {'room: payload only':>19s} {'min fraction for ' + str(a.want_payload) + ' B':>22s}")
for name, sig in SIGS.items():
    ov = base + sig
    a1, b1, c1 = budget - ov, budget / (1 + a.ecc) - ov, budget
    need = (ov + a.want_payload) * (1 + a.ecc) / a.capacity
    f = lambda v: str(int(v)) if v > 0 else "none"
    print(f"{name:10s} {ov:9d} {f(a1):>27s} {f(b1):>30s} {f(c1):>19s} {need * 100:>21.1f}%")
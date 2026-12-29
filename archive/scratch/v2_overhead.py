import argparse

CT = {1: 768, 2: 1088, 3: 1568}                    # ML-KEM ciphertext bytes
SIG = {"none": 0, "ML-DSA-44": 2420, "ML-DSA-65": 3309, "ML-DSA-87": 4627}   # FIPS 204 signature bytes
SLOT, LEN_FIELD, NONCE, TAG, PT_HDR = 32, 4, 12, 16, 10


def overhead(level, sig_len):
    return CT[level] + SLOT + LEN_FIELD + NONCE + PT_HDR + sig_len + TAG


ap = argparse.ArgumentParser()
ap.add_argument("--fraction", type=float, default=1.0,
                help="share of capacity the whole embedded stream may use (low-payload policy)")
ap.add_argument("--ecc", type=float, default=0.0, help="ECC expansion, 0.1 = 10 percent extra")
a = ap.parse_args()

for cap in (51660, 51652):          # the capacity figure is still a team decision
    budget = int(a.fraction * cap / (1 + a.ecc))
    print(f"\ncapacity {cap} B, fraction {a.fraction}, ecc {a.ecc}: stream budget {budget} B")
    print(f"{'level':>5} {'signature':>10} {'overhead B':>11} {'% of cap':>9} {'max payload B':>14}")
    for level in (1, 2, 3):
        for name, size in SIG.items():
            ov = overhead(level, size)
            room = budget - ov
            print(f"{level:>5} {name:>10} {ov:>11} {100 * ov / cap:>8.2f}% {room if room > 0 else 'none':>14}")
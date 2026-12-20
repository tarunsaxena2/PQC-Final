"""E5: imperceptibility. SNR, PSNR, BER over repeated trials per clip, payload at the policy fraction."""
import argparse
import time

import numpy as np
from e_common import *

ap = argparse.ArgumentParser()
ap.add_argument("--trials", type=int, default=30)
ap.add_argument("--fraction", type=float, default=0.30)
args = ap.parse_args()

clips, source, skipped = load_clips()
print(f"E5 | {source} | layer: {LAYER}")
for name, why in skipped:
    print(f"  skipped {name}: {why}")

rows = []
for name, cover in clips:
    cap = capacity_bytes(len(cover))
    n = int(cap * args.fraction)
    print(f"{name}: {len(cover)/44100:.1f} s, capacity {cap} B, payload {n} B")
    for trial in range(args.trials):
        rng = np.random.default_rng(1000 + trial)
        payload, ss = rng.bytes(n), rng.bytes(32)
        t0 = time.perf_counter()
        stego = embed(cover, payload, ss)
        t_embed = time.perf_counter() - t0
        snr, psnr = psnr_snr(cover, stego)
        try:
            _, got = extract(stego, ss)
            b = ber(payload, got)
            status = "ok"
        except Exception as exc:
            b, status = 1.0, type(exc).__name__
        rows.append({"clip": name, "trial": trial, "payload_B": n, "capacity_B": cap,
                     "fraction": args.fraction, "snr_dB": round(snr, 3), "psnr_dB": round(psnr, 3),
                     "ber": b, "status": status, "embed_s": round(t_embed, 4),
                     "source": source, "layer": LAYER})

write_csv("e5_results.csv", rows)

summary = []
print(f"\n{'clip':<22}{'SNR mean':>10}{'PSNR mean':>11}{'PSNR sd':>9}{'BER mean':>10}{'fail':>6}")
for name, _ in clips:
    r = [x for x in rows if x["clip"] == name]
    snr = np.array([x["snr_dB"] for x in r]); ps = np.array([x["psnr_dB"] for x in r])
    bs = np.array([x["ber"] for x in r]); fail = sum(x["status"] != "ok" for x in r)
    summary.append({"clip": name, "trials": len(r), "snr_mean": round(snr.mean(), 2),
                    "psnr_mean": round(ps.mean(), 2), "psnr_sd": round(ps.std(ddof=1), 3),
                    "ber_mean": float(bs.mean()), "failures": fail, "source": source})
    print(f"{name:<22}{snr.mean():>10.2f}{ps.mean():>11.2f}{ps.std(ddof=1):>9.3f}{bs.mean():>10.2e}{fail:>6}")
write_csv("e5_summary.csv", summary)
print("\nwrote results/v2/e5_results.csv and e5_summary.csv")

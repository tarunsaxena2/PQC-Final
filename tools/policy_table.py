import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import os
import numpy as np
from audio_v2_ref import capacity_bytes, embed
from audio_policy import MAX_FRACTION, policy_max_bytes

SR = 44100
SS = b"S" * 32
r = np.random.default_rng(2)
t = np.arange(SR * 20) / SR
cover = np.clip(4000 * np.sin(2 * np.pi * 220 * t) + r.normal(0, 300, len(t)), -20000, 20000).astype(np.int16)

cap = capacity_bytes(len(cover))
print(f"20 s clip: capacity {cap} B | policy cap {int(MAX_FRACTION*100)}% = {policy_max_bytes(len(cover))} B")
print(f"{'fraction':>9} {'payload B':>10} {'PSNR dB':>9}")
for frac in (0.10, 0.30, 0.63):
    n = int(cap * frac)
    stego = embed(cover, os.urandom(n), SS)
    d = stego.astype(float) - cover.astype(float)
    psnr = 10 * np.log10(32767 ** 2 / np.mean(d ** 2))
    print(f"{frac:>9.2f} {n:>10} {psnr:>9.2f}")
print()
print("NOTE: unused slots are filled with random bits, so distortion is the same at every fraction.")
print("The cap therefore limits ECC/overhead exposure and keeps a safety margin; it does not by itself")
print("reduce distortion. Decide with the team whether to leave unused frames untouched (see low_payload_policy.md).")

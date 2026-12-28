"""Day 1 design calculation: room for the file at 5% and 10% payload limits (44.1 kHz)."""
import math

SR, FRAME, BAND = 44100, 1024, 480
# ASSUMPTIONS - confirm with Vaibhav (sizes) and Uday (fields):
KEY_BLOB, SIGNATURE = 1088, 3309      # ML-KEM-768 ciphertext, ML-DSA-65 signature (ML-DSA-44 = 2420)
GCM, REPLAY, MISC = 12 + 16, 8 + 16, 16
FIXED = KEY_BLOB + SIGNATURE + GCM + REPLAY + MISC


def capacity(seconds):
    return (seconds * SR // FRAME) * BAND // 8


def raw_after_ecc(n):
    r = n * 223 // 255
    while r + math.ceil(r / 223) * 32 > n:
        r -= 1
    return r


def show(v):
    return str(v) if v > 0 else "NO ROOM"


print(f"fixed overhead assumed: {FIXED} B\n")
print(f"{'clip':>6} {'capacity B':>11} {'limit':>6} {'limit B':>8} {'file B ECC off':>15} {'file B ECC on':>14}")
for sec in (20, 60, 90):
    cap = capacity(sec)
    for frac in (0.05, 0.10):
        lim = int(cap * frac)
        print(f"{sec:>4} s {cap:>11} {int(frac * 100):>5}% {lim:>8} {show(lim - FIXED):>15} {show(raw_after_ecc(lim) - FIXED):>14}")
print("\nCurrent code: MAX_EMBED_FRACTION = 0.5 in code/audio_layer/audio_v2.py (provisional).")

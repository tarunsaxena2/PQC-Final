"""Week 1 Day 3: BER and PSNR for 1, 4, 16 KiB on a 20 s synthetic carrier."""
import csv
from pathlib import Path
import numpy as np

SR, SECONDS, SEED = 44100, 20, 12345
OUT = Path("results/week1/yatharth/ber_psnr.csv")

def synthetic_carrier():
    rng = np.random.default_rng(SEED)
    t = np.arange(SR * SECONDS) / SR
    x = (0.3 * np.sin(2*np.pi*220*t) + 0.2 * np.sin(2*np.pi*880*t)
         + 0.05 * rng.standard_normal(t.size))
    return np.clip(x * 32767, -32768, 32767).astype(np.int16)

def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767**2 / mse)

def ber(sent: bytes, got: bytes):
    a = np.unpackbits(np.frombuffer(sent, np.uint8))
    b = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(a.size, b.size)
    errs = int(np.sum(a[:n] != b[:n])) + abs(a.size - b.size)
    return errs / a.size

def embed(clip, payload):      # TODO: call the real embed code here
    raise NotImplementedError

def extract(stego, n_bytes):   # TODO: call the real extract code here
    raise NotImplementedError

if __name__ == "__main__":
    clip = synthetic_carrier()
    rows = []
    for kib in (1, 4, 16):
        payload = np.random.default_rng(kib).bytes(kib * 1024)
        stego = embed(clip, payload)
        got = extract(stego, len(payload))
        rows.append({"payload_KiB": kib, "BER": ber(payload, got),
                     "PSNR_dB": round(psnr(clip, stego), 2)})
        print(rows[-1])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader(); w.writerows(rows)
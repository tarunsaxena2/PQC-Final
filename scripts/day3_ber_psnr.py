"""Week 1 Day 3: BER and PSNR for 1, 4, 16 KiB on a 20 s synthetic carrier.
Uses the real functions from code/pqc_stego_benchmark.py."""
import csv
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import pqc_stego_benchmark as b # type: ignore

OUT = ROOT / "results" / "week1" / "yatharth" / "ber_psnr.csv"
K_PERM = bytes(range(16))  # fixed test key (real K_perm comes from HKDF at integration)


def ber(sent: bytes, got: bytes) -> float:
    a = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(a.size, g.size)
    errs = int(np.sum(a[:n] != g[:n])) + abs(a.size - g.size)
    return errs / a.size


if __name__ == "__main__":
    clip = b.make_synthetic_audio(seconds=20, fs=44100, seed=1)
    print("samples:", clip.size, "| capacity bits:", b.capacity_bits(clip.size),
          "| raw capacity bytes:", b.capacity_bits(clip.size) // 8)
    rows = []
    for kib in (1, 4, 16):
        payload = np.random.default_rng(kib).bytes(kib * 1024)
        stego, _ = b.embed_bits(clip, b.build_bits(payload), K_PERM)
        got = b.extract_body(stego, K_PERM)
        rows.append({
            "payload_KiB": kib,
            "BER": ber(payload, got),
            "PSNR_dB": round(b.psnr_db(clip, stego), 2),
            "SNR_dB": round(b.snr_db(clip, stego), 2),
            "dither": "on (code default)",
            "stage": "in-memory int16 (same values a 16-bit WAV would store)",
        })
        print(rows[-1])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("saved", OUT)

"""Week 2 Day 1: measure carrier WAVs and merge with sources.csv -> clip_info.csv"""
import csv
import hashlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "audio" / "carriers"
FRAME, BAND = 1024, 480  # same as FRAME and HI-LO in code/pqc_stego_benchmark.py

src = {}
if (D / "sources.csv").exists():
    with (D / "sources.csv").open(newline="", encoding="utf-8-sig") as f:
        src = {r["file"]: r for r in csv.DictReader(f)}

rows = []
for p in sorted(D.glob("*.wav")):
    fs, x = wavfile.read(p)
    x32 = x.astype(np.int32)
    peak = int(np.max(np.abs(x32))) if x.size else 0
    clipped = int(np.sum((x32 >= 32767) | (x32 <= -32768)))
    ok = (x.dtype == np.int16) and (x.ndim == 1) and (fs == 44100)
    s = src.get(p.name, {})
    rows.append({
        "file": p.name,
        "type": s.get("type", ""),
        "fs_hz": fs,
        "channels": 1 if x.ndim == 1 else x.shape[1],
        "dtype": str(x.dtype),
        "samples": x.shape[0],
        "seconds": round(x.shape[0] / fs, 2),
        "peak": peak,
        "peak_dBFS": round(20 * np.log10(peak / 32768), 2) if peak else "-inf",
        "clipped_samples": clipped,
        "format_ok": ok,
        "capacity_bytes": (x.shape[0] // FRAME) * BAND // 8,
        "sha256_first8": hashlib.sha256(p.read_bytes()).hexdigest()[:8],
        "source": s.get("source", ""),
        "url": s.get("url", ""),
        "licence": s.get("licence", ""),
        "access_date": s.get("access_date", ""),
    })
    flag = "" if ok and clipped == 0 else "   <-- CHECK"
    print(p.name, rows[-1]["seconds"], "s, peak", peak, "clipped", clipped, "ok", ok, flag)

out = D / "clip_info.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print("saved", out, "| clips:", len(rows))

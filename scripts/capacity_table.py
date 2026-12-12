"""Week 2 Day 4: maximum file size per clip, per ML-KEM level, with header and MAC overhead."""
import csv
import sys
from pathlib import Path
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

FIXED = int(sys.argv[sys.argv.index("--fixed") + 1]) if "--fixed" in sys.argv else 32
CT = {"ML-KEM-512": 768, "ML-KEM-768": 1088, "ML-KEM-1024": 1568}   # FIPS 203 ciphertext bytes
OUT = ROOT / "results" / "week2" / "yatharth" / "capacity_table.csv"

rows = []
for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
    fs, clip = wavfile.read(w)
    cap = a.capacity(clip)
    for level, ct in CT.items():
        hdr = FIXED + ct
        free = a.free_body_bytes(clip, hdr)
        rows.append({
            "clip": w.name, "seconds": round(len(clip) / fs, 2), "capacity_B": cap,
            "level": level, "header_B": hdr, "header_pct_of_capacity": round(100 * hdr / cap, 2),
            "free_body_B": free,
            "max_file_CBC_HMAC_B": a.max_file_bytes(free, "cbc"),
            "max_file_GCM_B": a.max_file_bytes(free, "gcm"),
        })
        print(rows[-1])
with OUT.open("w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=rows[0].keys())
    wr.writeheader(); wr.writerows(rows)
print("fixed header fields used:", FIXED, "B | saved", OUT)

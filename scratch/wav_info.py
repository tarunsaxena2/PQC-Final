import csv
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

folder = Path(sys.argv[1])
if not folder.is_dir():
    raise SystemExit(f"folder not found: {folder}")
files = sorted(folder.glob("*.wav"))
if not files:
    raise SystemExit(f"no .wav files in {folder}")

rows = []
for p in files:
    sr, x = wavfile.read(p)
    a = np.abs(x.astype(np.int32))
    rows.append({"clip": p.name, "sample_rate_Hz": sr, "duration_s": round(len(x) / sr, 2),
                 "peak": int(a.max()), "clipped_samples": int(np.sum(a >= 32767)),
                 "type": "speech or music", "source": "", "licence": ""})

out = Path("results") / "clip_info.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "clips ->", out)

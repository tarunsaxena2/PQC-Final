"""Collect the final audio-layer numbers from the result files into one markdown table.
Run: py -3.14 scripts/final_numbers.py
"""
import csv
import platform
import sys
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

R3 = ROOT / "results" / "week3" / "yatharth"
out = []


def rd(p):
    p = Path(p)
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def v(pkg):
    try:
        return version(pkg)
    except PackageNotFoundError:
        return "not installed"


out.append("## Software")
out.append(f"- Python {platform.python_version()} | {platform.platform()}")
for p in ("numpy", "scipy", "cryptography", "matplotlib", "psutil", "pytest"):
    out.append(f"- {p} {v(p)}")
try:
    import subprocess
    ff = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
except Exception:
    ff = "ffmpeg not found"
out.append(f"- {ff}")

out.append("\n## Code constants (audio_core.py)")
out.append(f"- FRAME N = {a.FRAME}, band = {a.LO}..{a.HI} ({a.HI - a.LO} coefficients/frame), default DELTA = {a.DELTA}")
import numpy as np
out.append(f"- capacity of a 20 s clip = {a.capacity(np.zeros(882000, dtype=np.int16))} B")

e5 = rd(R3 / "e5_summary.csv")
if e5:
    out.append("\n## E5 (e5_summary.csv)")
    out.append(f"- step {e5[0].get('step')}, trials per clip {sum(int(r.get('trials_ok', 0)) for r in e5) // len(e5)}, clips {len(e5)}")
    out.append("| clip | trials_ok | SNR_mean | PSNR_mean | BER_max | trials_with_errors |")
    out.append("|---|---|---|---|---|---|")
    for r in e5:
        out.append(f"| {r['clip']} | {r.get('trials_ok')} | {r.get('SNR_mean')} | {r.get('PSNR_mean')} | {r.get('BER_max')} | {r.get('trials_with_errors')} |")
else:
    out.append("\n## E5: e5_summary.csv NOT FOUND")

info = rd(ROOT / "audio" / "carriers" / "clip_info.csv")
if info:
    out.append("\n## Clips (clip_info.csv)")
    out.append("| file | type | seconds | peak_dBFS | clipped | source | licence |")
    out.append("|---|---|---|---|---|---|---|")
    for r in info:
        out.append(f"| {r['file']} | {r['type']} | {r['seconds']} | {r['peak_dBFS']} | {r['clipped_samples']} | {r['source']} | {r['licence']} |")
else:
    out.append("\n## Clips: audio/carriers/clip_info.csv NOT FOUND (rerun scripts/make_clip_info.py)")

text = "\n".join(out)
(ROOT / "report" / "tables").mkdir(parents=True, exist_ok=True)
(ROOT / "report" / "tables" / "final_numbers.md").write_text(text, encoding="utf-8")
print(text)

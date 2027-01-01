import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import numpy as np
from audio_layer import audio_core as A
from audio_layer import audio_v3 as V
from audio_layer.audio_io import load_wav

rng = np.random.default_rng(27)
SK, KP = bytes(range(32)), bytes(range(16, 32))
HDR, BODY = rng.bytes(1088), rng.bytes(2000)

def to16(x):
    return np.clip(np.rint(x), -32768, 32767).astype(np.int16)

DAMAGE = {"none": lambda s: s}
for n in (1, 100, 1023, 1025, 5000):
    DAMAGE[f"start trim {n}"] = lambda s, n=n: s[n:]
for n in (1, 1024, 44100, 220500):
    DAMAGE[f"end trim {n}"] = lambda s, n=n: s[:-n]
for sd in (0.3, 0.5, 0.8, 1, 2, 3):
    DAMAGE[f"noise sigma {sd}"] = lambda s, sd=sd: to16(s + np.random.default_rng(1).normal(0, sd, len(s)))
DAMAGE["volume 99%"] = lambda s: to16(s * 0.99)
DAMAGE["insert 10 samples"] = lambda s: np.insert(s, len(s) // 2, np.zeros(10, np.int16))

covers = {"synthetic 30 s": to16(rng.normal(0, 3000, 44100 * 30))}
for p in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
    try:
        covers[p.name] = load_wav(p)[0]
    except ValueError as exc:
        print("skipped", p.name, exc)

rows = ["| clip | damage | result |", "|---|---|---|"]
for name, cover in covers.items():
    try:
        stego = V.embed_all_v3(cover, HDR, BODY, KP, SK)
    except ValueError as exc:
        print("skipped", name, exc)
        continue
    for label, fn in DAMAGE.items():
        d = fn(stego)
        try:
            ok = (V.extract_header_v3(d, SK, len(HDR)) == HDR and
                  V.extract_body_v3(d, KP, SK, len(HDR), len(BODY)) == BODY)
            result = "recovered" if ok else "WRONG DATA (bug)"
        except (V.SyncError, V.EccError) as exc:
            result = f"not recovered ({type(exc).__name__})"
        except Exception as exc:
            result = f"UNEXPECTED {type(exc).__name__} (bug)"
        rows.append(f"| {name} | {label} | {result} |")

out = ROOT / "docs" / "v9"
out.mkdir(parents=True, exist_ok=True)
(out / "t27_recovery.md").write_text("\n".join(rows) + "\n", encoding="utf-8")

cap_rows = ["| clip | capacity B | limit | header+body coded limit B |", "|---|---|---|---|"]
for sec in (20, 60):
    cap = A.capacity(np.zeros(sec * 44100, np.int16))
    for frac in (0.05, 0.10):
        cap_rows.append(f"| {sec} s | {cap} | {int(frac * 100)}% | {int(cap * frac)} |")
(out / "capacity_table.md").write_text("\n".join(cap_rows) + "\n", encoding="utf-8")
print("\n".join(rows + [""] + cap_rows))

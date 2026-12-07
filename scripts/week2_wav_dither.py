"""Week 2 Day 3: WAV round trip on 6 clips, dither on/off. Optional arg: step size."""
import csv
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

CARRIERS = ROOT / "audio" / "carriers"
TMP = ROOT / "audio" / "stego_tmp"
OUT = ROOT / "results" / "week2" / "yatharth" / "wav_dither.csv"
STEP = float(sys.argv[1]) if len(sys.argv) > 1 else a.DELTA
K_PERM = bytes(range(16))          # fixed test key
HEADER = np.random.default_rng(7).bytes(1120)   # header-sized block (about 1.1 KB)
BODY = np.random.default_rng(8).bytes(16 * 1024)  # 16 KiB body


def ber(sent, got):
    s = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(s.size, g.size)
    return (int(np.sum(s[:n] != g[:n])) + abs(s.size - g.size)) / s.size


def psnr(x, y):
    mse = np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767.0 ** 2 / mse)


def run(clip, name, dither, guard):
    s = a.embed_header(clip, HEADER, STEP, dither=dither, guard=guard)
    s = a.embed_body(s, BODY, K_PERM, STEP, len(HEADER), dither=dither, guard=guard)
    p = TMP / f"{name}_{'d1' if dither else 'd0'}.wav"
    wavfile.write(p, 44100, s)                     # real 16-bit WAV on disk
    fs, back = wavfile.read(p)
    assert back.dtype == np.int16 and fs == 44100
    got_h = a.extract_header(back, len(HEADER), STEP)
    got_b = a.extract_body(back, K_PERM, STEP, len(HEADER), len(BODY))
    return ber(HEADER + BODY, got_h + got_b), psnr(clip, back)


if __name__ == "__main__":
    TMP.mkdir(parents=True, exist_ok=True)
    wavs = sorted(CARRIERS.glob("*.wav"))
    if not wavs:
        sys.exit(f"No WAVs in {CARRIERS}")
    rows = []
    for w in wavs:
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            print("SKIP (not 44.1k mono int16):", w.name); continue
        peak = int(np.max(np.abs(clip.astype(np.int32))))
        for dither in (True, False):
            row = {"clip": w.name, "step": STEP, "dither": "on" if dither else "off",
                   "peak": peak, "status": "ok", "BER": "", "PSNR_dB": ""}
            try:
                row["BER"], p = run(clip, w.stem, dither, guard=True)
                row["PSNR_dB"] = round(p, 2)
            except a.ClippingError as e:
                row["status"] = "GUARD: " + str(e)
                b, p = run(clip, w.stem, dither, guard=False)   # show what clipping would do
                row["BER"], row["PSNR_dB"] = b, round(p, 2)
                row["status"] += " (values below are with guard OFF)"
            rows.append(row)
            print(row)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader(); wr.writerows(rows)
    print("saved", OUT)
    bad = [r for r in rows if r["BER"] != "" and r["BER"] > 0]
    print("rows with BER > 0:", len(bad), "of", len(rows))

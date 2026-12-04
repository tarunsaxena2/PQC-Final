"""E7: robustness of the stego signal to noise, trimming, resampling and MP3.

Run: py -3.14 scripts/e7_robustness.py --step 6
Each clip is embedded once (1099 B header + 16 KiB body), then attacked, then extracted
with the same step and K_perm. BER is reported for header, body and total.
"""
import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a

OUT = ROOT / "results" / "week3" / "yatharth"
TMP = ROOT / "audio" / "stego_tmp" / "e7"
HEADER_LEN, BODY_LEN = 1099, 16 * 1024
K = bytes(range(16))


def ber(sent, got):
    s = np.unpackbits(np.frombuffer(sent, np.uint8))
    g = np.unpackbits(np.frombuffer(got, np.uint8))
    n = min(s.size, g.size)
    return (int(np.sum(s[:n] != g[:n])) + abs(s.size - g.size)) / s.size


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def load16(p):
    fs, x = wavfile.read(p)
    if x.ndim > 1:
        x = x[:, 0]
    return fs, x.astype(np.int16)


def via_resample(src, rate):
    mid, back = TMP / f"rs_{rate}.wav", TMP / f"rs_{rate}_back.wav"
    ff(["-i", str(src), "-ar", str(rate), "-c:a", "pcm_s16le", str(mid)])
    ff(["-i", str(mid), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(back)])
    return load16(back)[1]


def via_mp3(src, kbps):
    mp3, back = TMP / f"m_{kbps}.mp3", TMP / f"m_{kbps}_back.wav"
    ff(["-i", str(src), "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(mp3)])
    ff(["-i", str(mp3), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(back)])
    return load16(back)[1]


def align(ref, test, maxlag=3000, n=60000):
    """Shift test so it lines up with ref (cross-correlation on the first n samples)."""
    n = min(n, len(ref), len(test))
    c = correlate(test[:n].astype(float), ref[:n].astype(float), mode="full", method="fft")
    lags = np.arange(-(n - 1), n)
    m = np.abs(lags) <= maxlag
    lag = int(lags[m][np.argmax(c[m])])
    if lag > 0:
        t = test[lag:]
    elif lag < 0:
        t = np.concatenate([np.zeros(-lag, test.dtype), test])
    else:
        t = test
    if len(t) < len(ref):
        t = np.concatenate([t, np.zeros(len(ref) - len(t), t.dtype)])
    return t[:len(ref)], lag


def noisy(s, sigma, seed):
    r = np.random.default_rng(seed).normal(0, sigma, s.shape)
    return np.clip(np.rint(s + r), -32768, 32767).astype(np.int16)


def pad_to(x, n):
    return np.concatenate([x, np.zeros(max(0, n - len(x)), x.dtype)])[:n]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH. Open a new PowerShell window and check: ffmpeg -version")
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    step = args.step
    rows = []

    for w in sorted((ROOT / "audio" / "carriers").glob("*.wav")):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            print("SKIP:", w.name)
            continue
        rng = np.random.default_rng(42)
        header, body = rng.bytes(HEADER_LEN), rng.bytes(BODY_LEN)
        try:
            s = a.embed_header(clip, header, step, dither_seed=1)
            s = a.embed_body(s, body, K, step, HEADER_LEN, dither_seed=2)
        except a.ClippingError as e:
            print(w.stem, "GUARD, skipped:", e)
            continue
        sp = TMP / f"{w.stem}_stego.wav"
        wavfile.write(sp, 44100, s)
        N = len(s)

        attacks = [("none", "", lambda: s, False)]
        for sig in (0.5, 1, 2, 4, 8, 16):
            for seed in range(3):
                attacks.append((f"noise_{sig}LSB", f"seed{seed}",
                                lambda sig=sig, seed=seed: noisy(s, sig, seed), False))
        attacks += [
            ("trim_start_1_sample", "", lambda: s[1:], False),
            ("trim_start_1024_samples", "", lambda: s[1024:], False),
            ("trim_end_100_samples", "", lambda: s[:-100], False),
            ("trim_end_1s", "", lambda: s[:-44100], False),
            ("trim_end_1s_then_pad_to_original_length", "", lambda: pad_to(s[:-44100], N), False),
            ("resample_22050_and_back", "", lambda: via_resample(sp, 22050), True),
            ("resample_48000_and_back", "", lambda: via_resample(sp, 48000), True),
            ("mp3_320k", "", lambda: via_mp3(sp, 320), True),
            ("mp3_192k", "", lambda: via_mp3(sp, 192), True),
            ("mp3_128k", "", lambda: via_mp3(sp, 128), True),
        ]

        for name, param, fn, do_align in attacks:
            try:
                x = fn()
            except Exception as e:
                rows.append({"clip": w.stem, "attack": name, "param": param, "aligned": "no",
                             "len_after": "", "lag": "", "BER": "", "BER_header": "",
                             "BER_body": "", "status": f"attack_failed: {type(e).__name__}: {e}"})
                print(w.stem, name, "attack failed:", e)
                continue
            variants = [("no", x, "")]
            if do_align:
                xa, lag = align(s, x)
                variants.append(("yes", xa, lag))
            for al, xv, lag in variants:
                row = {"clip": w.stem, "attack": name + ("_aligned" if al == "yes" else ""),
                       "param": param, "aligned": al, "len_after": len(xv), "lag": lag,
                       "BER": "", "BER_header": "", "BER_body": "", "status": "ok"}
                try:
                    h = a.extract_header(xv, HEADER_LEN, step)
                    b = a.extract_body(xv, K, step, HEADER_LEN, BODY_LEN)
                    row.update(BER=ber(header + body, h + b), BER_header=ber(header, h),
                               BER_body=ber(body, b))
                except Exception as e:
                    row["status"] = f"extract_error: {type(e).__name__}: {e}"
                rows.append(row)
                print(w.stem, row["attack"], row["param"], "BER", row["BER"], row["status"])

    raw = OUT / "e7_raw.csv"
    with raw.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
    print("saved", raw)

    by = {}
    for r in rows:
        if r["BER"] != "":
            by.setdefault(r["attack"], []).append(r["BER"])
    summ = [{"attack": k, "n": len(v), "BER_mean": round(float(np.mean(v)), 5),
             "BER_min": round(min(v), 5), "BER_max": round(max(v), 5),
             "n_with_BER0": sum(1 for x in v if x == 0)} for k, v in by.items()]
    sp2 = OUT / "e7_summary.csv"
    with sp2.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=summ[0].keys())
        wr.writeheader()
        wr.writerows(summ)
    print("saved", sp2)
    for s_ in summ:
        print(s_)

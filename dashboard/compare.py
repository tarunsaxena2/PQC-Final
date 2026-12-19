"""Original audio versus stego audio: every number is computed from the two sample arrays passed in.
Nothing is assigned or typed in. x = original, y = stego (int16 mono). Reuses metrics.py for the standard measures.
"""
import io

import numpy as np
from scipy import signal
from scipy.io import wavfile

import metrics as M


class CompareError(ValueError):
    """The two files cannot be compared (not WAV, not 16-bit mono, different sample rate)."""


def read_wav_bytes(data, label):
    try:
        rate, x = wavfile.read(io.BytesIO(data))
    except Exception:
        raise CompareError("%s is not a readable WAV file" % label) from None
    if x.ndim != 1:
        raise CompareError("%s is not mono (the project uses mono audio)" % label)
    if x.dtype != np.int16:
        raise CompareError("%s is not 16-bit PCM (found %s)" % (label, x.dtype))
    return rate, x


def align(rx, x, ry, y):
    """-> (x, y, note). Same sample rate is required; a length difference is cut to the shorter file and reported."""
    if rx != ry:
        raise CompareError("sample rates differ: %d Hz and %d Hz" % (rx, ry))
    note = ""
    if len(x) != len(y):
        n = min(len(x), len(y))
        note = "lengths differ (%d and %d samples): only the first %d samples are compared" % (len(x), len(y), n)
        x, y = x[:n], y[:n]
    return x, y, note


def log_spectral_distance(x, y, rate, nperseg=1024):
    """Mean over frames of the root-mean-square difference of the two log power spectra (dB)."""
    _, _, a = signal.stft(x.astype(np.float64), rate, nperseg=nperseg)
    _, _, b = signal.stft(y.astype(np.float64), rate, nperseg=nperseg)
    la, lb = 10 * np.log10(np.abs(a) ** 2 + 1e-10), 10 * np.log10(np.abs(b) ** 2 + 1e-10)
    return float(np.mean(np.sqrt(np.mean((la - lb) ** 2, axis=0))))


def frame_snr(x, y, frame=1024):
    """SNR in dB for each frame (None where the frame is unchanged or silent)."""
    x, y = x.astype(np.float64), y.astype(np.float64)
    n = len(x) // frame
    a = x[:n * frame].reshape(n, frame)
    d = a - y[:n * frame].reshape(n, frame)
    s, e = np.sum(a ** 2, axis=1), np.sum(d ** 2, axis=1)
    out = np.full(n, np.nan)
    ok = (s > 0) & (e > 0)
    out[ok] = 10 * np.log10(s[ok] / e[ok])
    return out


def difference_histogram(x, y):
    d = y.astype(np.int32) - x.astype(np.int32)
    vals, counts = np.unique(d, return_counts=True)
    return vals, counts


def parameters(x, y, rate):
    """-> list of rows (group, name, value, unit, meaning, threshold, verdict). Verdict only where a threshold exists."""
    q = M.all_quality(x, y)
    imp = {r["check"]: r for r in M.imperceptibility(x, y)["checks"]}
    d = y.astype(np.int32) - x.astype(np.int32)
    xf, yf = x.astype(np.float64), y.astype(np.float64)
    rms_x, rms_y = float(np.sqrt(np.mean(xf ** 2))), float(np.sqrt(np.mean(yf ** 2)))
    db = lambda v: float("-inf") if v == 0 else 20 * np.log10(v / M.PEAK)  # noqa: E731
    bits = M.bit_change_percent(x.tobytes(), y.tobytes())

    def row(group, name, value, unit, meaning, thr=None, ok=None):
        return (group, name, value, unit, meaning, thr, ("PASS" if ok else "FAIL") if ok is not None else "")

    rows = [
        row("File", "Samples compared", int(len(x)), "samples", "number of samples in each file"),
        row("File", "Sample rate", int(rate), "Hz", "same in both files"),
        row("File", "Duration", len(x) / rate, "s", "length of the clip"),
        row("Change", "Changed samples", q["changed_samples"], "samples", "samples whose value is different"),
        row("Change", "Changed samples (percent)", q["changed_percent"], "%", "share of all samples that changed"),
        row("Change", "Largest change", q["max_abs_diff"], "levels", "biggest absolute difference of one sample (int16 steps)"),
        row("Change", "Mean absolute change", float(np.mean(np.abs(d))), "levels", "average size of the difference"),
        row("Change", "Bits changed (percent)", bits, "%", "share of all bits in the sample data that flipped"),
        row("Error", "MSE", q["MSE"], "", "mean squared error between the files"),
        row("Error", "RMSE", q["RMSE"], "levels", "square root of MSE"),
        row("Quality", "SNR", q["SNR_dB"], "dB", "signal to noise: original against the change", ">= %.0f" % M.SNR_MIN_DB,
            imp["SNR (dB)"]["pass"]),
        row("Quality", "PSNR", q["PSNR_dB"], "dB", "peak signal to noise (peak 32767)", ">= %.0f" % M.PSNR_MIN_DB,
            imp["PSNR (dB)"]["pass"]),
        row("Quality", "Segmental SNR", q["segmental_SNR_dB"], "dB", "mean SNR over 1024-sample frames that changed"),
        row("Quality", "SSIM", q["SSIM"], "", "structural similarity, 1.0 = identical", ">= %.2f" % M.SSIM_MIN,
            imp["SSIM"]["pass"]),
        row("Quality", "Correlation", q["CC"], "", "how closely the two waveforms move together, 1.0 = identical"),
        row("Spectrum", "Log spectral distance", log_spectral_distance(x, y, rate), "dB",
            "average difference of the two spectra, 0 = identical"),
        row("Level", "RMS level original", db(rms_x), "dBFS", "loudness of the original"),
        row("Level", "RMS level stego", db(rms_y), "dBFS", "loudness of the stego file"),
        row("Level", "Peak original / stego", "%d / %d" % (int(np.max(np.abs(x.astype(np.int32)))), int(np.max(np.abs(y.astype(np.int32))))),
            "levels", "highest sample value in each file"),
    ]
    return rows


def is_wav(data):
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"


def properties(x, rate, nbytes):
    """What one audio is like (no second file needed): list of (name, value, unit)."""
    xf = x.astype(np.float64)
    n = min(len(xf), 1 << 18)
    spec = np.abs(np.fft.rfft(xf[:n] * np.hanning(n)))
    freq = np.fft.rfftfreq(n, 1 / rate)
    tot = float(np.sum(spec))
    centroid = float(np.sum(freq * spec) / tot) if tot > 0 else 0.0
    roll = float(freq[min(len(freq) - 1, int(np.searchsorted(np.cumsum(spec), 0.95 * tot)))]) if tot > 0 else 0.0
    rms = float(np.sqrt(np.mean(xf ** 2)))
    peak = float(np.max(np.abs(xf))) if len(xf) else 0.0
    zc = float(np.mean(np.abs(np.diff(np.signbit(x).astype(np.int8))))) if len(x) > 1 else 0.0
    db = lambda v: float("-inf") if v == 0 else 20 * np.log10(v / M.PEAK)  # noqa: E731
    return [("Duration", len(x) / rate, "s"), ("Sample rate", int(rate), "Hz"), ("Samples", int(len(x)), "samples"),
            ("File size", int(nbytes), "bytes"), ("RMS level", db(rms), "dBFS"), ("Peak level", db(peak), "dBFS"),
            ("Crest factor", float("inf") if rms == 0 else 20 * np.log10(peak / rms), "dB"),
            ("Spectral centroid", centroid, "Hz"), ("95% of the energy below", roll, "Hz"),
            ("Zero-crossing rate", zc, "per sample")]


def verdict(x, y):
    return M.imperceptibility(x, y)


def rows_csv(rows):
    out = io.StringIO()
    import csv
    w = csv.writer(out)
    w.writerow(["group", "parameter", "value", "unit", "meaning", "threshold", "verdict"])
    for g, n, v, u, m, t, ok in rows:
        w.writerow([g, n, "%.6g" % v if isinstance(v, float) else v, u, m, t or "", ok])
    return out.getvalue().encode("utf-8")

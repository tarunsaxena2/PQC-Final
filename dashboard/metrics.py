"""Quality, error and avalanche metrics. Every value is computed from the arrays / bytes passed in.

x = cover (original) samples, y = stego samples, both int16 mono. PSNR and SNR use the same formulas as
scripts/e5_imperceptibility.py (peak 32767).
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d

PEAK = 32767.0
L_RANGE = 65535.0          # int16 dynamic range, used by SSIM
SNR_MIN_DB = 20.0          # IFPI guideline for audio watermarking
PSNR_MIN_DB = 40.0         # project dashboard threshold (objective check only)
SSIM_MIN = 0.99            # project dashboard threshold (objective check only)


def _f(a):
    return np.asarray(a, dtype=np.float64)


def mse(x, y):
    return float(np.mean((_f(x) - _f(y)) ** 2))


def rmse(x, y):
    return float(np.sqrt(mse(x, y)))


def psnr_db(x, y):
    m = mse(x, y)
    return float("inf") if m == 0 else float(10 * np.log10(PEAK ** 2 / m))


def snr_db(x, y):
    x, y = _f(x), _f(y)
    noise = np.sum((x - y) ** 2)
    if noise == 0:
        return float("inf")
    signal = np.sum(x ** 2)
    return float("-inf") if signal == 0 else float(10 * np.log10(signal / noise))


def segmental_snr_db(x, y, frame=1024):
    """Mean SNR over frames that have both signal and change (silent / untouched frames are skipped)."""
    x, y = _f(x), _f(y)
    n = len(x) // frame
    a = x[:n * frame].reshape(n, frame)
    d = a - y[:n * frame].reshape(n, frame)
    s, e = np.sum(a ** 2, axis=1), np.sum(d ** 2, axis=1)
    use = (s > 0) & (e > 0)
    return float(np.mean(10 * np.log10(s[use] / e[use]))) if use.any() else float("nan")


def ssim(x, y, sigma=1.5):
    """1-D structural similarity with a Gaussian window (K1 = 0.01, K2 = 0.03)."""
    x, y = _f(x), _f(y)
    c1, c2 = (0.01 * L_RANGE) ** 2, (0.03 * L_RANGE) ** 2

    def blur(a):
        return gaussian_filter1d(a, sigma, mode="reflect", truncate=3.5)

    mx, my = blur(x), blur(y)
    vx, vy = blur(x * x) - mx * mx, blur(y * y) - my * my
    cov = blur(x * y) - mx * my
    s = ((2 * mx * my + c1) * (2 * cov + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))
    return float(np.mean(s))


def correlation(x, y):
    """Pearson correlation coefficient. nan if either signal is constant."""
    x, y = _f(x), _f(y)
    x, y = x - x.mean(), y - y.mean()
    den = np.sqrt(np.sum(x * x) * np.sum(y * y))
    return float(np.sum(x * y) / den) if den else float("nan")


def bit_errors(sent: bytes, got: bytes):
    """-> (wrong bits, total bits). Missing or extra bytes count as wrong."""
    a = np.unpackbits(np.frombuffer(bytes(sent), np.uint8))
    b = np.unpackbits(np.frombuffer(bytes(got), np.uint8))
    n = min(a.size, b.size)
    return int(np.sum(a[:n] != b[:n])) + abs(a.size - b.size), max(a.size, b.size)


def ber(sent: bytes, got: bytes):
    wrong, total = bit_errors(sent, got)
    return wrong / total if total else 0.0


def bit_change_percent(a: bytes, b: bytes):
    return 100.0 * ber(a, b)


def flip_bit(data: bytes, i: int) -> bytes:
    out = bytearray(data)
    out[i // 8] ^= 0x80 >> (i % 8)
    return bytes(out)


def imperceptibility(x, y):
    """Objective checks only (no listening test, no PESQ / ODG)."""
    checks = [("SNR (dB)", snr_db(x, y), SNR_MIN_DB), ("PSNR (dB)", psnr_db(x, y), PSNR_MIN_DB),
              ("SSIM", ssim(x, y), SSIM_MIN)]
    rows = [{"check": n, "value": v, "minimum": t, "pass": bool(v >= t)} for n, v, t in checks]
    passed = sum(r["pass"] for r in rows)
    verdict = "PASS" if passed == len(rows) else "PARTLY" if passed else "FAIL"
    return {"checks": rows, "passed": passed, "total": len(rows), "verdict": verdict}


def all_quality(x, y):
    d = np.asarray(y, dtype=np.int32) - np.asarray(x, dtype=np.int32)
    changed = int(np.count_nonzero(d))
    return {"MSE": mse(x, y), "RMSE": rmse(x, y), "PSNR_dB": psnr_db(x, y), "SNR_dB": snr_db(x, y),
            "segmental_SNR_dB": segmental_snr_db(x, y), "SSIM": ssim(x, y), "CC": correlation(x, y),
            "changed_samples": changed, "changed_percent": 100.0 * changed / d.size,
            "max_abs_diff": int(np.max(np.abs(d))), "total_samples": int(d.size)}

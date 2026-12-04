"""E9: statistical steganalysis of QIM, cover vs stego at 10, 30 and 63 percent of capacity.

Run: py -3.14 scripts/e9_steganalysis.py --step 6
Statistics on the mid-band DCT coefficients, v = coefficient / step:
  parity    : counts of even and odd round(v), 2x2 chi-square cover vs stego
  offset    : |v - round(v)| in 10 bins over [0, 0.5], 2x10 chi-square cover vs stego
  Cramer's V is reported because chi-square alone grows with sample size.
Also: statistics on the header region only, and a check of the plaintext magic.
"""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.stats import chi2_contingency
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
sys.path.insert(0, str(ROOT / "code"))
import audio_core as a
import container as c

OUT = ROOT / "results" / "week3" / "yatharth"
FRACS = (0.10, 0.30, 0.63)
NB = 10


def band_flat(clip):
    F, X = a._transform(clip)
    return X[:, a.LO:a.HI].reshape(-1)


def stats(flat, step):
    v = flat / step
    q = np.rint(v)
    off = np.abs(v - q)
    hist = np.histogram(off, bins=NB, range=(0, 0.5))[0]
    par = np.bincount((q % 2).astype(int), minlength=2)
    return hist, par


def two_sample(t1, t2, correction=False):
    tab = np.vstack([t1, t2])
    tab = tab[:, tab.sum(axis=0) > 0]
    chi2, p, dof, _ = chi2_contingency(tab, correction=correction)
    v = float(np.sqrt(chi2 / (tab.sum() * (min(tab.shape) - 1))))
    return float(chi2), float(p), v


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=a.DELTA)
    args = ap.parse_args()
    step = args.step
    OUT.mkdir(parents=True, exist_ok=True)
    rows, plot = [], {}

    for ci, w in enumerate(sorted((ROOT / "audio" / "carriers").glob("*.wav"))):
        fs, clip = wavfile.read(w)
        if clip.dtype != np.int16 or clip.ndim != 1 or fs != 44100:
            print("SKIP:", w.name)
            continue
        cap = a.capacity(clip)
        cover = band_flat(clip)
        h_cov, p_cov = stats(cover, step)
        magic_cover = a.extract_header(clip, 4, step) == c.MAGIC
        for frac in FRACS:
            rng = np.random.default_rng(500 + ci)
            total = int(frac * cap)
            body_len = total - 1099
            hdr = c.header_encode(c.Header(level=2, mode=0, kem_ct=rng.bytes(1088), body_len=body_len))
            assert len(hdr) == 1099
            row = {"clip": w.stem, "fraction": frac, "payload_B": total, "step": step, "status": "ok"}
            try:
                s = a.embed_header(clip, hdr, step, dither_seed=1)
                s = a.embed_body(s, rng.bytes(body_len), rng.bytes(16), step, len(hdr), dither_seed=2)
            except Exception as e:
                row["status"] = f"{type(e).__name__}: {e}"
                rows.append(row)
                print(row)
                continue
            st = band_flat(s)
            h_st, p_st = stats(st, step)
            chi_o, p_o, v_o = two_sample(h_cov, h_st)
            chi_p, p_p, v_p = two_sample(p_cov, p_st)
            nh = 8 * len(hdr)
            hh_c, _ = stats(cover[:nh], step)
            hh_s, _ = stats(st[:nh], step)
            chi_h, p_h, v_h = two_sample(hh_c, hh_s)
            row.update({
                "offset_chi2": round(chi_o, 1), "offset_p": p_o, "offset_cramersV": round(v_o, 4),
                "parity_chi2": round(chi_p, 3), "parity_p": p_p, "parity_cramersV": round(v_p, 5),
                "firstbin_cover": round(h_cov[0] / h_cov.sum(), 4),
                "firstbin_stego": round(h_st[0] / h_st.sum(), 4),
                "header_region_chi2": round(chi_h, 1), "header_region_p": p_h,
                "header_region_cramersV": round(v_h, 4),
                "header_firstbin_cover": round(hh_c[0] / hh_c.sum(), 4),
                "header_firstbin_stego": round(hh_s[0] / hh_s.sum(), 4),
                "magic_read_stego_true_step": a.extract_header(s, 4, step) == c.MAGIC,
                "magic_read_cover_true_step": magic_cover,
                "magic_read_stego_step_minus1": a.extract_header(s, 4, step - 1) == c.MAGIC,
                "magic_read_stego_step_plus1": a.extract_header(s, 4, step + 1) == c.MAGIC,
            })
            rows.append(row)
            print({k: row[k] for k in ("clip", "fraction", "offset_cramersV", "parity_cramersV",
                                       "header_region_cramersV", "magic_read_stego_true_step")})
            if frac == FRACS[-1]:
                plot[w.stem] = (h_cov / h_cov.sum(), h_st / h_st.sum())

    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with (OUT / "e9_results.csv").open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)
    print("saved", OUT / "e9_results.csv")

    if plot:
        fig, axs = plt.subplots(2, 3, figsize=(12, 6), sharey=False)
        edges = np.linspace(0, 0.5, NB + 1)
        mid = (edges[:-1] + edges[1:]) / 2
        for ax, (name, (hc, hs)) in zip(axs.ravel(), plot.items()):
            ax.bar(mid - 0.008, hc, width=0.016, label="cover")
            ax.bar(mid + 0.008, hs, width=0.016, label="stego 63%")
            ax.set_title(name)
            ax.set_xlabel("|v - round(v)|, v = coeff / step")
            ax.set_ylabel("fraction of band coefficients")
            ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(OUT / "e9_offset_hist.png", dpi=150)
        print("saved", OUT / "e9_offset_hist.png")

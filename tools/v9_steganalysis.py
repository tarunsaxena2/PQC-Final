import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from audio_layer import audio_core as A
from audio_layer import audio_v3 as V
from audio_layer.audio_io import load_wav

SEG = 5 * 44100 // A.FRAME
REPEATS = 2
FRACTIONS = [0.01, 0.025, 0.05, 0.10]
rng = np.random.default_rng(44)

def features(x):
    _, X = A._transform(x[2 * A.FRAME:])
    C = X[:, A.LO:A.LO + A.BAND] / A.DELTA
    rows = []
    for s in range(0, len(C) - SEG + 1, SEG):
        c = C[s:s + SEG].ravel()
        big = c[np.abs(c) >= 5]
        d = np.abs(big - np.rint(big))
        h = np.histogram(d, 16, (0, 0.5))[0] / max(len(d), 1)
        z = (c - c.mean()) / (c.std() + 1e-9)
        rows.append([*h, d.mean() if len(d) else 0, h[0] - 1 / 16, 16 * ((h - 1 / 16) ** 2).sum(),
                     c.mean(), c.std(), (z ** 4).mean(),
                     *(np.histogram(z, 16, (-4, 4))[0] / len(z))])
    return rows

def marker_score(x):
    _, X = A._transform(x[A.FRAME:2 * A.FRAME])
    c = X[0, A.LO:A.LO + V.SYNC_BITS] / A.DELTA
    return -np.abs(c - np.rint(c)).mean()

def control(cover):
    data = cover[2 * A.FRAME:]
    F, X = A._transform(data)
    out = cover.copy()
    out[2 * A.FRAME:] = A._write(data, X, F, 1, True, True)
    return out

def stego(cover, frac):
    header = rng.bytes(1088)
    room = int(A.capacity(cover) * frac) - V.coded_len(len(header))
    n = room
    while n > 0 and V.coded_len(n) > room:
        n -= 1
    if n <= 0:
        raise SystemExit("clip too short for %.1f%% payload" % (frac * 100))
    return V.embed_all_v3(cover, header, rng.bytes(n), rng.bytes(16), rng.bytes(32), fraction=frac)

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "audio" / "clips60"
clips = [load_wav(p)[0] for p in sorted(folder.glob("*.wav"))]
if len(clips) < 20:
    raise SystemExit("need at least 20 clips, found %d in %s" % (len(clips), folder))

makers = {"control (no payload)": control}
for f in FRACTIONS:
    makers["%g%%" % (f * 100)] = lambda c, f=f: stego(c, f)

base = [features(c) for c in clips]
base_marker = [marker_score(c) for c in clips]
lines = ["| payload | classifier | AUC mean | sd |", "|---|---|---|---|"]
for name, make in makers.items():
    X, y, g, marks = [], [], [], []
    for i, cover in enumerate(clips):
        for _ in range(REPEATS):
            s = make(cover)
            marks.append(marker_score(s))
            rows = features(s)
            X += base[i] + rows
            y += [0] * len(base[i]) + [1] * len(rows)
            g += [i] * (len(base[i]) + len(rows))
    X, y, g = np.array(X), np.array(y), np.array(g)
    models = {"logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
              "boosting": HistGradientBoostingClassifier(random_state=0)}
    for label, model in models.items():
        aucs = []
        for tr, te in GroupKFold(5).split(X, y, g):
            model.fit(X[tr], y[tr])
            aucs.append(roc_auc_score(y[te], model.predict_proba(X[te])[:, 1]))
        lines.append("| %s | %s | %.3f | %.3f |" % (name, label, np.mean(aucs), np.std(aucs)))
        print(lines[-1], flush=True)
    auc = roc_auc_score([0] * len(clips) + [1] * len(marks), base_marker + marks)
    lines.append("| %s | sync marker only | %.3f | - |" % (name, auc))
    print(lines[-1], flush=True)

(ROOT / "docs" / "v9" / "ml_steganalysis_results.md").write_text(
    "Clips: %d. Pass mark: AUC <= 0.60.\n\n" % len(clips) + "\n".join(lines) + "\n", encoding="utf-8")

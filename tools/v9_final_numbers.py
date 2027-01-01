import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import numpy as np
from audio_layer import audio_core as A # type: ignore
from audio_layer import audio_v3 as V # type: ignore
from audio_layer.audio_io import load_wav # type: ignore

rng = np.random.default_rng(55)
clips = [load_wav(p)[0] for p in sorted((ROOT / "audio" / "clips60").glob("*.wav"))]
if not clips:
    raise SystemExit("no clips in audio/clips60")
levels = [0, 0.3, 0.5, 0.8, 1, 2]
psnr, ber, lost = [], {s: [] for s in levels}, {s: 0 for s in levels}
for c in clips:
    seed, kp, hdr = rng.bytes(16), rng.bytes(16), rng.bytes(1088)
    body = rng.bytes(int(A.capacity(c) * 0.10) - len(hdr))
    st = V.embed_all_v3(c, hdr, body, kp, seed, ecc=False)
    mse = np.mean((st.astype(float) - c) ** 2)
    psnr.append(10 * np.log10(32767.0 ** 2 / mse))
    sent = np.unpackbits(np.frombuffer(hdr + body, np.uint8))
    for s in levels:
        d = np.clip(np.rint(st + rng.normal(0, s, len(st))), -32768, 32767).astype(np.int16)
        try:
            got = (V.extract_header_v3(d, seed, len(hdr), ecc=False) +
                   V.extract_body_v3(d, kp, seed, len(hdr), len(body), ecc=False))
            ber[s].append(np.mean(sent != np.unpackbits(np.frombuffer(got, np.uint8))))
        except V.SyncError:
            lost[s] += 1

auc = (ROOT / "docs" / "v9" / "ml_steganalysis_results.md").read_text(encoding="utf-8")
vals = [float(r.split("|")[3]) for r in auc.splitlines()
        if r.startswith("|") and "%" in r.split("|")[1]]
if not vals:
    raise SystemExit("no AUC rows found")
verdict = ("The hidden data is detectable: the highest AUC was %.3f, above the 0.60 pass mark." % max(vals)
           if max(vals) > 0.60 else
           "AUC stayed at or below 0.60 (highest %.3f). This does not show that hidden data cannot be detected." % max(vals))

out = ["## 6.12b Audio layer: detectability and robustness", "",
       verdict, "", auc, "",
       "PSNR at the 10%% payload limit, %d clips: mean %.2f dB, minimum %.2f dB." % (len(clips), np.mean(psnr), min(psnr)),
       "", "| added noise (sigma) | raw BER before ECC | clips with sync lost |", "|---|---|---|"]
for s in levels:
    b = "%.5f" % np.mean(ber[s]) if ber[s] else "n/a"
    out.append("| %s | %s | %d of %d |" % (s, b, lost[s], len(clips)))
out += ["", "MP3 compression and resampling are not survived. End trimming and inserted samples are not supported."]
(ROOT / "docs" / "v9" / "6_12b_draft.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

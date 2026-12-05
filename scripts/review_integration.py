"""Container -> audio -> container round trip using Uday's byte adapters."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code")); sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import container as c
import audio_core as a
from scipy.io import wavfile
fs, clip = wavfile.read(ROOT / "audio" / "carriers" / "speech1.wav")
keys = bytes(range(64)); k_perm = keys[16:32]
data = np.random.default_rng(1).bytes(4000)
n = c.body_length(len(data))
h = c.Header(level=2, mode=0, kem_ct=bytes(1088), body_len=n)
body = c.pack_bytes(data, keys, h)          # CONFIRM name and signature against container.py
hdr = c.header_encode(h)
print("body bytes:", len(body), "expected:", n)
s = a.embed_all(clip, hdr, body, k_perm)
h2 = c.header_decode(a.extract_header(s, len(hdr)))
body2 = a.extract_body(s, k_perm, a.DELTA, len(hdr), h2.body_len)
print("round trip OK:", c.unpack_bytes(body2, keys, h2) == data)

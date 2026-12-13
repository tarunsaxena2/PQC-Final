import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
import container as c

payload = b"secret message from Uday " * 20
bad = 0


def attempt(fn):
    global bad
    try:
        out = fn()
    except c.ContainerError:
        return "rejected"
    if out != payload:
        bad += 1
        return "WRONG BYTES"
    return "file recovered"


print(f"payload {len(payload)} B (demo values; the KEM field is random bytes here)")
print(f"{'mode':14s} {'cipher':9s} {'hdr B':>6s} {'body B':>6s}  {'normal':16s}  {'wrong key':9s}  {'flip header bit':15s}  flip body bit")
for mode in (c.MODE_PQC, c.MODE_HYBRID_X25519, c.MODE_HYBRID_QKDSIM):
    for gcm in (False, True):
        keys, wrong = os.urandom(64), os.urandom(64)
        h = c.Header(level=2, mode=mode, kem_ct=os.urandom(c.ct_len(2, mode)),
                     body_len=c.body_length(len(payload), gcm), gcm=gcm)
        bits = c.pack(payload, keys, h)
        raw = bytearray(c.header_encode(h))
        raw[20] ^= 1
        tampered = bits.copy()
        tampered[len(tampered) // 2] ^= 1
        r1 = attempt(lambda: c.unpack(bits, keys, h))
        r2 = attempt(lambda: c.unpack(bits, wrong, h))
        r3 = attempt(lambda: c.unpack(bits, keys, c.header_decode(bytes(raw))))
        r4 = attempt(lambda: c.unpack(tampered, keys, h))
        print(f"{c.MODE_NAMES[mode]:14s} {'GCM' if gcm else 'CBC+HMAC':9s} {len(raw):6d} {h.body_len:6d}  {r1:16s}  {r2:9s}  {r3:15s}  {r4}")
print("PROBLEM: wrong bytes returned" if bad else "all attacks rejected, no wrong bytes returned")
sys.exit(1 if bad else 0)
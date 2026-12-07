"""Week 2 Day 5: edge-case probe of Uday's container layer (real signatures)."""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import container as c

KEYS = bytes(range(64))
BAD_KEYS = bytes(range(1, 65))
accepted_bad = []


def hdr(n, gcm=False, ct=None, mode=0):
    return c.Header(level=2, mode=mode, kem_ct=ct if ct is not None else bytes(1088),
                    body_len=c.body_length(n, gcm), gcm=gcm)


def attempt(name, fn, should_fail):
    try:
        out = fn()
        verdict = "ACCEPTED"
        detail = f"{type(out).__name__}"
        if should_fail:
            accepted_bad.append(name)
            verdict = "ACCEPTED  <-- PROBLEM (should be rejected)"
    except c.ContainerError as e:
        verdict, detail = "REJECTED (ContainerError)", str(e)
    except Exception as e:
        verdict, detail = f"OTHER {type(e).__name__}", str(e)
        if should_fail:
            detail += "  <-- not a clean ContainerError"
    print(f"{name:42s} {verdict:44s} {detail}")


if __name__ == "__main__":
    print("body_length(n) CBC:", [(n, c.body_length(n)) for n in (0, 1, 15, 16, 17)])
    print("expected CBC 16+(n//16+1)*16+32:", [(n, 16 + (n // 16 + 1) * 16 + 32) for n in (0, 1, 15, 16, 17)])
    print("body_length(n) GCM:", [(n, c.body_length(n, gcm=True)) for n in (0, 1, 15, 16, 17)])
    print()

    # round trips (should succeed and equal the input)
    for gcm in (False, True):
        for n in (0, 1, 15, 16, 17, 1_048_576):
            d = np.random.default_rng(n).bytes(n)
            h = hdr(n, gcm)
            try:
                ok = c.unpack(c.pack(d, KEYS, h), KEYS, h) == d
                print(f"round trip {n:>8} B gcm={gcm!s:5}          {'OK' if ok else 'MISMATCH  <-- PROBLEM'}")
            except Exception as e:
                print(f"round trip {n:>8} B gcm={gcm!s:5}          {type(e).__name__}: {e}  <-- PROBLEM")
    print()

    # tampering and wrong inputs (all should be rejected)
    d = b"hello world, container review"
    h = hdr(len(d))
    bits = c.pack(d, KEYS, h)
    print("packed body bits:", len(bits), "=", len(bits) // 8, "bytes")
    for label, i in (("first bit (IV)", 0), ("middle bit (ciphertext)", len(bits) // 2),
                     ("last bit (tag)", len(bits) - 1)):
        bad = np.array(bits, copy=True); bad[i] ^= 1
        attempt(f"flip {label}", lambda bad=bad: c.unpack(bad, KEYS, h), True)
    attempt("wrong key", lambda: c.unpack(bits, BAD_KEYS, h), True)
    attempt("different kem_ct in header (MAC covers header)",
            lambda: c.unpack(bits, KEYS, hdr(len(d), ct=bytes([1]) * 1088)), True)
    attempt("different mode byte in header",
            lambda: c.unpack(bits, KEYS, hdr(len(d), mode=1)), True)
    attempt("truncated body (-8 bits)", lambda: c.unpack(bits[:-8], KEYS, h), True)
    attempt("empty body", lambda: c.unpack(np.zeros(0, dtype=np.uint8), KEYS, h), True)
    print()

    # header_decode edge cases
    raw = c.header_encode(hdr(len(d)))
    attempt("header_decode good", lambda: c.header_decode(raw), False)
    attempt("header_decode bad magic", lambda: c.header_decode(b"XXXX" + raw[4:]), True)
    attempt("header_decode bad version", lambda: c.header_decode(raw[:4] + bytes([99]) + raw[5:]), True)
    attempt("header_decode unknown level", lambda: c.header_decode(raw[:5] + bytes([9]) + raw[6:]), True)
    attempt("header_decode truncated", lambda: c.header_decode(raw[:50]), True)
    attempt("header_decode empty", lambda: c.header_decode(b""), True)
    print()
    print("Rejected-input cases that were ACCEPTED:", len(accepted_bad))
    for n in accepted_bad:
        print("  -", n)
    if accepted_bad:
        print("If the tamper and wrong-key cases are accepted, pack/unpack is probably still the stub.")




"""Extra measurements. Dashboard only: nothing in code/ changes, so the report's numbers are unaffected.

Every value returned here is computed when it is asked for.
"""
import hashlib
import sys
import time


import pipeline as P

sys.path.insert(0, str(P.ROOT / "scripts"))
import e9_steganalysis as E9  # noqa: E402
from key_layer import signing as S  # noqa: E402

SENDER_DOMAIN = b"PQC-STEGO dashboard stego-file signature v1"


# ---------------- 1. ML-DSA signatures ----------------
def _signed_message(stego: bytes):
    return SENDER_DOMAIN + hashlib.sha256(stego).digest()


def sign_stego(signing_key: bytes, stego: bytes):
    """Sender's ML-DSA-65 signature over the whole stego file (kept in a separate file)."""
    with S._oqs().Signature(S.DEFAULT_ALG, signing_key) as sig:
        t0 = time.perf_counter()
        out = bytes(sig.sign(_signed_message(stego)))
    return out, (time.perf_counter() - t0) * 1000


def verify_stego(verification_key: bytes, stego: bytes, signature: bytes):
    """-> (genuine file accepted, copy with one bit flipped accepted, ms). Bad input is just 'not valid'."""
    def check(data):
        try:
            with S._oqs().Signature(S.DEFAULT_ALG) as sig:
                return bool(sig.verify(_signed_message(data), bytes(signature), bytes(verification_key)))
        except Exception:
            return False

    t0 = time.perf_counter()
    ok = check(stego)
    ms = (time.perf_counter() - t0) * 1000
    changed = bytearray(stego)
    changed[len(changed) // 2] ^= 1
    return ok, check(bytes(changed)), ms


def receiver_key_check(ek: bytes, level: int):
    """The project's signing.py: the receiver signs ek, the sender verifies it; a swapped ek must fail."""
    vk, sk = S.generate_signing_keys()
    signature = S.sign_ek(sk, ek, level)
    swapped = bytearray(ek)
    swapped[0] ^= 1
    return {"genuine": S.verify_ek(vk, ek, level, signature), "swapped": S.verify_ek(vk, bytes(swapped), level, signature),
            "vk_bytes": len(vk), "signature_bytes": len(signature), "fingerprint": S.fingerprint(vk)}


# ---------------- 2. steganalysis ----------------
def steganalysis(original, stego, header_bytes, step=None):
    """The project's E9 statistics (scripts/e9_steganalysis.py) on your two files."""
    step = step or P.A.DELTA
    cover, marked = E9.band_flat(original), E9.band_flat(stego)
    rows, hists = [], None
    regions = [("Whole file", slice(None)), ("Header region only", slice(0, 8 * header_bytes))]
    for region, part in regions:
        h0, p0 = E9.stats(cover[part], step)
        h1, p1 = E9.stats(marked[part], step)
        if hists is None:
            hists = (h0 / h0.sum(), h1 / h1.sum())
        for name, a, b in (("offset from step grid", h0, h1), ("even / odd parity", p0, p1)):
            chi2, p, v = E9.two_sample(a, b)
            rows.append({"Region": region, "Statistic": name, "Chi-square": chi2, "p-value": p, "Cramer's V": v})
    return rows, hists

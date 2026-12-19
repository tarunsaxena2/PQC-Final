import hashlib, hmac
import numpy as np

def kdf(secret: bytes, label: bytes, n: int = 16) -> bytes:
    return hmac.new(secret, label, hashlib.sha256).digest()[:n]

def keyed_perm(key: bytes, n: int) -> np.ndarray:
    seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
    return np.random.default_rng(seed).permutation(n)

def layout(ss: bytes, capacity_bits: int, hdr_bits: int = 64):
    k_hdr = kdf(ss, b"hdr-pos")
    k_perm = kdf(ss, b"body-perm")
    hdr_slots = keyed_perm(k_hdr, capacity_bits)[:hdr_bits]
    rest = np.setdiff1d(np.arange(capacity_bits), hdr_slots)
    body_slots = rest[keyed_perm(k_perm, len(rest))]
    return hdr_slots, body_slots

if __name__ == "__main__":
    C = 51652 * 8
    h1, b1 = layout(b"A" * 32, C)
    h2, b2 = layout(b"A" * 32, C)
    h3, b3 = layout(b"B" * 32, C)
    assert (h1 == h2).all() and (b1 == b2).all(), "not deterministic"
    assert not (h1 == h3).all(), "not key-dependent"
    assert len(set(h1) & set(b1)) == 0, "header/body overlap"
    assert len(h1) + len(b1) == C, "slots lost"
    print("OK: deterministic, key-dependent, disjoint, complete")
    print("header slots (first 8):", h1[:8])

import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import container_v2 as v2

MODES = (v2.MODE_PQC, v2.MODE_HYBRID_X25519, v2.MODE_HYBRID_QKDSIM)


def fake_signer(key, size=3309):
    """Stand-in for ML-DSA, same size as an ML-DSA-65 signature. NOT a real signature."""
    def sign(msg):
        tag = hmac.new(key, msg, hashlib.sha256).digest()
        return (tag * (size // 32 + 1))[:size]
    return sign


def fake_verifier(key, size=3309):
    sign = fake_signer(key, size)
    return lambda msg, sig: hmac.compare_digest(sign(msg), sig)


def make_message(payload, mode=v2.MODE_PQC, level=2, signer=None):
    ek = os.urandom(1184)                       # stand-in for the receiver public key bytes
    k_aes, k_perm = os.urandom(32), os.urandom(16)
    kem_ct = os.urandom(v2.CT_LEN[level])
    slot = os.urandom(32) if mode == v2.MODE_HYBRID_X25519 else None
    wire, sealed = v2.pack_v2(payload, k_aes, level, mode, kem_ct, ek, slot32=slot, signer=signer)
    return {"ek": ek, "k_aes": k_aes, "k_perm": k_perm, "level": level, "mode": mode, "kem_ct": kem_ct,
            "slot": slot, "wire": wire, "sealed": sealed, "payload": payload}


def receive(m, wire=None, sealed=None, candidates=None, verify=None, require=False,
            level=None, ek=None, max_sealed=10 ** 7):
    wire = m["wire"] if wire is None else wire
    sealed = m["sealed"] if sealed is None else sealed
    ek = m["ek"] if ek is None else ek
    level = m["level"] if level is None else level
    blob = v2.read_blob(wire, ek, level, max_sealed)
    store = {m["k_perm"]: sealed}

    def read_sealed(k_perm, n):                 # right positions give the sealed block, others give noise
        data = store.get(k_perm)
        return data if data is not None and len(data) == n else os.urandom(n)

    cands = [(m["mode"], m["k_aes"], m["k_perm"])] if candidates is None else candidates
    opened = v2.open_with_candidates(blob, cands, read_sealed)
    return v2.finalize(opened, blob, ek, verify, require)


def forge(m, plaintext):
    """Seal a chosen plaintext with the right key (as a buggy sender could) to test the parser bounds."""
    nonce = os.urandom(v2.NONCE_LEN)
    slen = v2.NONCE_LEN + len(plaintext) + v2.TAG_LEN
    plain_blob = m["kem_ct"] + (m["slot"] or bytes(32)) + slen.to_bytes(4, "big")
    aad = b"PQCS2" + bytes([m["level"]]) + plain_blob
    sealed = nonce + AESGCM(m["k_aes"]).encrypt(nonce, plaintext, aad)
    return v2._xor(plain_blob, v2._mask(m["ek"], len(plain_blob))), sealed
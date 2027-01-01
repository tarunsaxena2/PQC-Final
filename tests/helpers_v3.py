import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import container_v3 as v3
from helpers_v2 import fake_signer, fake_verifier   # noqa: F401 (re-exported for the v3 tests)

MODES = (v3.MODE_PQC, v3.MODE_HYBRID_X25519, v3.MODE_HYBRID_QKDSIM)
NOW = 1_800_000_000


def make_message(payload, mode=v3.MODE_PQC, level=2, signer=None, now=NOW, msg_id=None, mask_seed=b"",
                 ek=None, kem_ct=None, slot=None, k_aes=None):
    ek = os.urandom(1184) if ek is None else ek
    k_aes = os.urandom(32) if k_aes is None else k_aes
    k_perm = os.urandom(16)
    kem_ct = os.urandom(v3.CT_LEN[level]) if kem_ct is None else kem_ct
    if slot is None and mode == v3.MODE_HYBRID_X25519:
        slot = os.urandom(32)
    wire, sealed = v3.pack_v3(payload, k_aes, level, mode, kem_ct, ek, slot32=slot, signer=signer,
                              mask_seed=mask_seed, now=now, msg_id=msg_id)
    return {"ek": ek, "k_aes": k_aes, "k_perm": k_perm, "level": level, "mode": mode, "kem_ct": kem_ct,
            "slot": slot, "wire": wire, "sealed": sealed, "payload": payload, "mask_seed": mask_seed}


def receive(m, wire=None, sealed=None, candidates=None, verify=None, require=False, level=None, ek=None,
            max_sealed=10 ** 7, mask_seed=None, guard=None, now=NOW, max_age=v3.MAX_AGE_SECONDS,
            max_future=v3.MAX_FUTURE_SECONDS):
    wire = m["wire"] if wire is None else wire
    sealed = m["sealed"] if sealed is None else sealed
    ek = m["ek"] if ek is None else ek
    level = m["level"] if level is None else level
    mask_seed = m["mask_seed"] if mask_seed is None else mask_seed
    blob = v3.read_blob(wire, ek, level, max_sealed, mask_seed)
    store = {m["k_perm"]: sealed}

    def read_sealed(k_perm, n):                  # the right position gives the sealed block, others give noise
        data = store.get(k_perm)
        return data if data is not None and len(data) == n else os.urandom(n)

    cands = [(m["mode"], m["k_aes"], m["k_perm"])] if candidates is None else candidates
    opened = v3.open_with_candidates(blob, cands, read_sealed)
    return v3.finalize(opened, blob, ek, verify, require, guard, now, max_age, max_future)


def forge(m, plaintext):
    """Seal a chosen plaintext with the right key (as a buggy sender could) to test the parser."""
    nonce = os.urandom(v3.NONCE_LEN)
    slen = v3.NONCE_LEN + len(plaintext) + v3.TAG_LEN
    plain_blob = m["kem_ct"] + (m["slot"] or bytes(32)) + slen.to_bytes(4, "big")
    sealed = nonce + AESGCM(m["k_aes"]).encrypt(nonce, plaintext, b"PQCS3" + bytes([m["level"]]) + plain_blob)
    return v3._xor(plain_blob, v3._mask(m["ek"], len(plain_blob), m["mask_seed"])), sealed
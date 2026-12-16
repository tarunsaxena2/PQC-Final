"""Per-mode session keys for the v2 container (Week 5). Owner: Vaibhav Gautam.

What Uday (container) and Tarun (facade) asked for: K_AES (32 B) and K_perm (16 B) for each mode.

Sender (hide):
    ct, keys, mode = sender_session_keys("receiver_768.ek", mode=None, qkd_keyfile=None)
    keys.k_aes (32 B), keys.k_perm (16 B); put `ct` into the header; keys.zeroise() when done.

Receiver (extract): the mode is not trusted before the data authenticates, so every candidate mode is derived and
the container tries them in order; the wrong mode fails the AES-GCM tag because the mode is bound into the keys.
    ct = <KEM ciphertext read from the header>
    candidates = receiver_candidate_keys("receiver_768.dk.enc", passphrase, ct, qkd_keyfile=None)
    for mode, keys in candidates.items(): ...   # keys.k_aes, keys.k_perm

Which modes are candidates (decided by the key file and the ciphertext length, both public facts):
    hybrid key pair (ct 1,120 B)     -> hybrid-x25519
    plain key pair  (ct 768/1,088/1,568 B) -> pqc, and hybrid-qkdsim only if a QKD key file is given
Without the QKD key file hybrid-qkdsim is simply not a candidate, so extraction fails cleanly (test T11).
"""
from __future__ import annotations

from .interface import FIPS203_SIZES, KeyLayerError, zeroise
from .keygen_tool import X_LEN, decapsulate_from_file, ek_file_info, encapsulate_to_file_key
from .keys_v2 import DEFAULT_AES_BITS, KeysV2, derive_for_mode_v2
from .modes import MODE_NAMES


def level_from_ct_length(n: int):
    """-> (level, hybrid) from the KEM ciphertext length, or raise a plain error."""
    for level, sizes in FIPS203_SIZES.items():
        if n == sizes[2]:
            return level, False
        if level == 768 and n == sizes[2] + X_LEN:
            return level, True
    raise KeyLayerError("ciphertext has a wrong length for any ML-KEM level")


def sender_session_keys(ek_path, mode: str | None = None, qkd_keyfile=None, *, backend: str = "auto",
                        aes_bits: int = DEFAULT_AES_BITS):
    """Sender: one fresh encapsulation -> (ct bytes, KeysV2, mode). mode=None follows the key file."""
    level, hybrid = ek_file_info(ek_path)
    if mode is None:
        mode = "hybrid-x25519" if hybrid else "pqc"
    if mode not in MODE_NAMES:
        raise KeyLayerError(f"unknown mode {mode!r}; use one of {MODE_NAMES}")
    if mode == "hybrid-x25519" and not hybrid:
        raise KeyLayerError("hybrid-x25519 needs a hybrid receiver key file (make one with keygen)")
    if mode != "hybrid-x25519" and hybrid:
        raise KeyLayerError("this receiver key file is a hybrid-x25519 key: use mode hybrid-x25519")
    if mode == "hybrid-qkdsim" and qkd_keyfile is None:
        raise KeyLayerError("hybrid-qkdsim needs the simulated-QKD key file")
    ct, ss, _b, level = encapsulate_to_file_key(ek_path, backend=backend)
    try:
        keys = derive_for_mode_v2(mode, bytes(ss), qkd_keyfile, level=level, aes_bits=aes_bits)
    finally:
        zeroise(ss)
    return ct, keys, mode


def receiver_candidate_keys(dk_path, passphrase: str, ct: bytes, qkd_keyfile=None, *, backend: str = "auto",
                            aes_bits: int = DEFAULT_AES_BITS) -> dict:
    """Receiver: {mode: KeysV2} for every mode that is possible for this key file and ciphertext.

    Raises DkStorageError for a wrong passphrase and KeyLayerError for a ciphertext that does not fit the key.
    The caller must call .zeroise() on every KeysV2 when done.
    """
    level, hybrid = level_from_ct_length(len(ct))
    ss, _b = decapsulate_from_file(dk_path, ct, passphrase, backend=backend)
    out: dict = {}
    try:
        modes = ["hybrid-x25519"] if hybrid else ["pqc"] + (["hybrid-qkdsim"] if qkd_keyfile is not None else [])
        for m in modes:
            out[m] = derive_for_mode_v2(m, bytes(ss), qkd_keyfile if m == "hybrid-qkdsim" else None,
                                        level=level, aes_bits=aes_bits)
    except Exception:
        for k in out.values():
            k.zeroise()
        raise
    finally:
        zeroise(ss)
    return out

"""Hide / extract modes as the key layer sees them (V7-3).

pqc            : keys = derive_keys(ss)
hybrid-x25519  : ss is already the combined X25519 + ML-KEM-768 secret (see hybrid_x25519.py)
hybrid-qkdsim  : keys = derive_keys(ss, K_QKD), K_QKD read from a simulated-QKD key file
                 shared out of band. This is a SIMULATION, not quantum security.
"""
from __future__ import annotations

from .interface import KeyLayerError, derive_keys, read_qkd_keyfile

MODE_NAMES = ("pqc", "hybrid-x25519", "hybrid-qkdsim")
MODE_CODE = {"pqc": 0, "hybrid-x25519": 1, "hybrid-qkdsim": 2}   # same numbers as container.MODE_*


def derive_for_mode(mode: str, ss: bytes, qkd_keyfile=None) -> bytes:
    """64-byte key block for a mode. hybrid-qkdsim without a readable key file fails cleanly."""
    if mode not in MODE_NAMES:
        raise KeyLayerError(f"unknown mode {mode!r}; use one of {MODE_NAMES}")
    if mode == "hybrid-qkdsim":
        if qkd_keyfile is None:
            raise KeyLayerError("hybrid-qkdsim needs the simulated-QKD key file")
        return derive_keys(ss, read_qkd_keyfile(qkd_keyfile))
    return derive_keys(ss)

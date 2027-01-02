"""PROTOTYPE: keyed-dither QIM on top of audio_v3. Not production code; v3 files are not compatible.
Use:  import keyed_dither_prototype as P;  with P.keyed(key32): V.embed_all_v3(...) / V.extract_*_v3(...)
Each DCT coefficient gets its own secret lattice offset in [0, 2*step)."""
import contextlib
import hashlib

import numpy as np

from audio_layer import audio_core as A
from audio_layer import audio_v3 as V


def _offsets(key, label, n, step):
    raw = hashlib.shake_256(b"PQCS-proto-dither" + label + bytes(key)).digest(4 * n)
    return np.frombuffer(raw, dtype="<u4") / 2.0 ** 32 * 2 * step


@contextlib.contextmanager
def keyed(key):
    old = A._qim_set, A._read, V._marker_at

    def qim_set(X, F, pos, bits, step):
        label = b"marker" if F == 1 else b"data"
        flat = X[:, A.LO:A.HI].reshape(-1).copy()
        d = _offsets(key, label, flat.size, step)[pos]
        v = (flat[pos] - d) / step
        q = np.rint(v)
        wrong = (q % 2).astype(np.int8) != bits
        q = np.where(wrong, q + np.where(v >= q, 1.0, -1.0), q)
        flat[pos] = q * step + d
        X[:, A.LO:A.HI] = flat.reshape(F, A.BAND)

    def read(stego, pos, step):
        F, X = A._transform(stego)
        flat = X[:, A.LO:A.HI].reshape(-1)
        d = _offsets(key, b"data", flat.size, step)[pos]
        return (np.rint((flat[pos] - d) / step) % 2).astype(np.uint8)

    def marker_at(stego, off, marker, step):
        frame = stego[off:off + A.FRAME]
        if len(frame) < A.FRAME:
            return None
        _, X = A._transform(frame)
        d = _offsets(key, b"marker", A.BAND, step)[:V.SYNC_BITS]
        v = (X[0, A.LO:A.LO + V.SYNC_BITS] - d) / step
        wrong = int(np.count_nonzero((np.rint(v) % 2).astype(np.uint8) != marker))
        lattice = 2 * np.rint((v - marker) / 2) + marker
        return wrong, float(np.sum((v - lattice) ** 2))

    A._qim_set, A._read, V._marker_at = qim_set, read, marker_at
    try:
        yield
    finally:
        A._qim_set, A._read, V._marker_at = old

"""BB84 software SIMULATION (Week 2 Day 2). Not quantum security.

Core taken from the team benchmark script (sifting, QBER sampling, Cascade-style reconciliation,
verification tag, privacy amplification, retries). Added here:
  * `eve=True`: an intercept-resend eavesdropper (about 25 % QBER on the sifted bits), for test T16;
  * `key_bob`: the key Bob derives from his corrected bits, so tests can check agreement.
With eve=False and the same rng, Alice's key and the byte counts equal the benchmark script's.
"""
from __future__ import annotations

import hashlib

import numpy as np


def _par(a, idx):
    return int(a[idx].sum() & 1)


def bb84_session(n, qber, rng, sample_frac=0.25, abort_q=0.11, passes=6, eve=False):
    a_bits = rng.integers(0, 2, n, dtype=np.int8)
    a_bas = rng.integers(0, 2, n, dtype=np.int8)
    b_bas = rng.integers(0, 2, n, dtype=np.int8)
    flips = (rng.random(n) < qber).astype(np.int8)
    rnd = rng.integers(0, 2, n, dtype=np.int8)
    if eve:   # intercept-resend: Eve measures in a random basis and resends what she saw
        e_bas = rng.integers(0, 2, n, dtype=np.int8)
        e_rnd = rng.integers(0, 2, n, dtype=np.int8)
        e_bits = np.where(e_bas == a_bas, a_bits, e_rnd).astype(np.int8)
        match = a_bas == b_bas
        # matched bases: Bob reads Eve's bit if his basis equals hers, else a random bit
        b_bits = np.where(match, np.where(b_bas == e_bas, e_bits ^ flips, rnd), rnd).astype(np.int8)
    else:
        match = a_bas == b_bas
        b_bits = np.where(match, a_bits ^ flips, rnd).astype(np.int8)
    idx = np.flatnonzero(match)
    A, B = a_bits[idx], b_bits[idx]
    m = len(idx)
    ns = int(m * sample_frac)
    perm = rng.permutation(m)
    samp, rest = perm[:ns], np.sort(perm[ns:])
    q_est = float(np.mean(A[samp] != B[samp])) if ns else 0.0
    st = dict(qubits=n, sifted=m, sample=ns, qber_est=q_est, leaked=0, classical_bytes=0,
              ok=False, aborted=False, key=None, key_bob=None, eve=eve)
    st["classical_bytes"] = 2 * (n // 8) + ns // 8 + 1
    if q_est > abort_q:
        st["aborted"] = True
        return st
    A, B = A[rest].copy(), B[rest].copy()
    L = len(A)
    leaked = 0
    q_use = max(q_est, 0.005)
    k1 = max(4, int(0.73 / q_use))
    for p in range(passes):
        k = min(L, k1 * (2 ** (p % 4)))
        order = np.arange(L) if p == 0 else rng.permutation(L)
        for s in range(0, L, k):
            blk = order[s:s + k]
            leaked += 1
            if _par(A, blk) != _par(B, blk):
                lo = blk
                while len(lo) > 1:
                    h = len(lo) // 2
                    leaked += 1
                    if _par(A, lo[:h]) != _par(B, lo[:h]):
                        lo = lo[:h]
                    else:
                        lo = lo[h:]
                B[lo[0]] ^= 1
    leaked += 32  # verification tag
    tag_ok = hashlib.sha256(A.tobytes()).digest()[:4] == hashlib.sha256(B.tobytes()).digest()[:4]
    final_bits = L - leaked - 64   # privacy amplification removes leaked bits and a 64-bit margin
    st["leaked"] = leaked
    st["classical_bytes"] += (leaked + 7) // 8
    st["final_bits"] = max(0, final_bits)
    st["tag_ok"] = tag_ok
    if tag_ok and final_bits >= 128:
        st["ok"] = True
        st["key"] = hashlib.sha256(np.packbits(A).tobytes()).digest()[:16]
        st["key_bob"] = hashlib.sha256(np.packbits(B).tobytes()).digest()[:16]
    return st


def bb84_exchange(n=2048, qber=0.02, rng=None, max_sessions=6, eve=False):
    """Retries until a session succeeds or max_sessions is reached. -> (key or None, stats)."""
    rng = rng or np.random.default_rng()
    tot_bytes, tot_q, sessions = 0, 0, 0
    last = None
    for _ in range(max_sessions):
        sessions += 1
        last = bb84_session(n, qber, rng, eve=eve)
        tot_bytes += last["classical_bytes"]
        tot_q += n
        if last["ok"]:
            break
    last = dict(last)
    last.update(classical_bytes=tot_bytes, qubits=tot_q, sessions=sessions)
    return last["key"], last

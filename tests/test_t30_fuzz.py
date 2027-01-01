import os
import random
import time

import pytest

import container_v3 as v3
from helpers_v3 import MODES, NOW, fake_signer, fake_verifier, forge, make_message, receive

SEED = 2026                      # report this seed with the results
PER_GROUP = 2000                 # 3 modes x signed/unsigned x 2000 = 12,000 mutated containers, plus 4,000 forged plaintexts


def mutate(rng, data):
    b = bytearray(data)
    n = len(b)
    kind = rng.choice(["bit", "bits", "byte", "bytes", "trunc", "extend", "zero", "swap", "dup"])
    if kind == "bit":
        i = rng.randrange(n * 8)
        b[i // 8] ^= 1 << (i % 8)
    elif kind == "bits":
        for _ in range(rng.randint(2, 16)):
            i = rng.randrange(n * 8)
            b[i // 8] ^= 1 << (i % 8)
    elif kind == "byte":
        b[rng.randrange(n)] = rng.randrange(256)
    elif kind == "bytes":
        for _ in range(rng.randint(2, 32)):
            b[rng.randrange(n)] = rng.randrange(256)
    elif kind == "trunc":
        del b[rng.randrange(n):]
    elif kind == "extend":
        b += rng.randbytes(rng.randint(1, 64))
    elif kind == "zero":
        i = rng.randrange(n)
        j = min(n, i + rng.randint(1, 64))
        b[i:j] = bytes(j - i)
    elif kind == "swap":
        i, j = rng.randrange(n), rng.randrange(n)
        b[i], b[j] = b[j], b[i]
    else:
        i = rng.randrange(n)
        j = min(n, i + rng.randint(1, 64))
        b[i:i] = b[i:j]
    return bytes(b)


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_mutated_containers_never_crash_hang_or_leak(mode, signed):
    rng = random.Random(SEED + 10 * mode + signed)
    key = os.urandom(32)
    verify = fake_verifier(key) if signed else None
    m = make_message(os.urandom(300), mode, 2, fake_signer(key) if signed else None)
    failures, rejected, slowest = [], 0, 0.0
    for i in range(PER_GROUP):
        wire, sealed = m["wire"], m["sealed"]
        which = rng.choice(("wire", "sealed", "both"))
        for _ in range(5):
            w2 = mutate(rng, wire) if which in ("wire", "both") else wire
            s2 = mutate(rng, sealed) if which in ("sealed", "both") else sealed
            if (w2, s2) != (wire, sealed):
                break
        else:
            w2 = bytes([wire[0] ^ 1]) + wire[1:]
        t0 = time.perf_counter()
        try:
            receive(m, wire=w2, sealed=s2, verify=verify, require=signed)
        except v3.ContainerError:
            rejected += 1
        except Exception as e:                               # noqa: BLE001 - any other type is a bug
            failures.append((i, type(e).__name__, w2[:12].hex(), len(w2), len(s2)))
        else:
            failures.append((i, "ACCEPTED", w2[:12].hex(), len(w2), len(s2)))
        slowest = max(slowest, time.perf_counter() - t0)
    assert not failures, f"seed {SEED + 10 * mode + signed}; first failures: {failures[:5]}"
    assert rejected == PER_GROUP and slowest < 2.0


def test_forged_plaintexts_parse_safely():
    rng = random.Random(SEED)
    m = make_message(b"x", v3.MODE_PQC)
    base = (bytes([3, 0, 0, 0]) + (0).to_bytes(2, "big") + NOW.to_bytes(8, "big") + os.urandom(16)
            + (5).to_bytes(4, "big") + b"hello")
    accepted = rejected = 0
    for i in range(4000):
        kind = i % 4
        if kind == 0:
            pt = rng.randbytes(rng.randint(0, 300))
        elif kind == 1:
            pt = base[:rng.randrange(len(base) + 1)]
        elif kind == 2:
            pt = base + rng.randbytes(rng.randint(1, 40))
        else:
            b = bytearray(base)
            for _ in range(rng.randint(1, 6)):
                b[rng.randrange(34)] = rng.randrange(256)         # header fields only
            pt = bytes(b)
        wire, sealed = forge(m, pt)
        try:
            res = receive(m, wire=wire, sealed=sealed, max_age=None, max_future=None)
        except v3.ContainerError:
            rejected += 1
        else:
            accepted += 1
            assert isinstance(res.payload, bytes) and len(res.msg_id) == 16
    assert accepted + rejected == 4000 and rejected > 3000
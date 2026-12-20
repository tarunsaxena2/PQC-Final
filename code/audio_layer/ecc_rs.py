"""Reed-Solomon error correction over GF(256) (Week 5, V8-6, audio layer). No third-party package.

RS(255, 223): every block of up to 223 data bytes gets 32 parity bytes and up to 16 wrong BYTES per block are corrected.
The last block may be shorter (a shortened code). Wrong bytes come from audio damage that flips embedded bits
(noise, light compression). It does NOT fix lost alignment (trimming, resampling): that needs a sync marker, not done.

  encode(data, nsym=32) -> bytes        data + parity, length coded_len(len(data))
  decode(coded, n, nsym=32) -> bytes    the original n bytes, or RsError if a block has too many errors
  coded_len(n, nsym=32) -> int
"""

PRIM = 0x11D
NSYM = 32
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= PRIM
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


class RsError(ValueError):
    """A block has more wrong bytes than the code can correct."""


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _div(a, b):
    return 0 if a == 0 else _EXP[_LOG[a] - _LOG[b] + 255]


def _inv(a):
    return _EXP[255 - _LOG[a]]


def _pmul(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            r[i + j] ^= _mul(a, b)
    return r


_GEN = {}


def _generator(nsym):
    if nsym not in _GEN:
        g = [1]
        for i in range(nsym):
            g = _pmul(g, [1, _EXP[i]])
        _GEN[nsym] = g
    return _GEN[nsym]


def _encode_block(msg, nsym):
    gen = _generator(nsym)
    out = list(msg) + [0] * nsym
    for i in range(len(msg)):
        c = out[i]
        if c:
            for j in range(1, len(gen)):
                out[i + j] ^= _mul(gen[j], c)
    return list(msg) + out[len(msg):]


def _eval(p, x):            # p: highest degree first
    y = p[0]
    for c in p[1:]:
        y = _mul(y, x) ^ c
    return y


def _eval_low(p, x):        # p: lowest degree first
    y = 0
    for c in reversed(p):
        y = _mul(y, x) ^ c
    return y


def _decode_block(cw, nsym):
    cw = list(cw)
    n = len(cw)
    synd = [_eval(cw, _EXP[j]) for j in range(nsym)]
    if not any(synd):
        return cw[:n - nsym]
    sigma, prev, L, m, b = [1], [1], 0, 1, 1          # Berlekamp-Massey, polynomials lowest degree first
    for k in range(nsym):
        d = synd[k]
        for i in range(1, L + 1):
            if i < len(sigma):
                d ^= _mul(sigma[i], synd[k - i])
        if d == 0:
            m += 1
            continue
        coef = _div(d, b)
        t = sigma[:]
        sigma = sigma + [0] * max(0, len(prev) + m - len(sigma))
        for i, bv in enumerate(prev):
            sigma[i + m] ^= _mul(coef, bv)
        if 2 * L <= k:
            L, prev, b, m = k + 1 - L, t, d, 1
        else:
            m += 1
    while len(sigma) > 1 and sigma[-1] == 0:
        sigma.pop()
    if L == 0 or len(sigma) - 1 != L or 2 * L > nsym:
        raise RsError("too many wrong bytes in a block")
    pos = [i for i in range(n) if _eval_low(sigma, _inv(_EXP[(n - 1 - i) % 255])) == 0]
    if len(pos) != L:
        raise RsError("too many wrong bytes in a block")
    omega = [0] * nsym                                  # (S(x) * sigma(x)) mod x^nsym, lowest degree first
    for i in range(nsym):
        for j in range(min(i + 1, len(sigma))):
            omega[i] ^= _mul(sigma[j], synd[i - j])
    dsig = [sigma[i] if i % 2 == 1 else 0 for i in range(1, len(sigma))]   # formal derivative, lowest degree first
    for i in pos:
        x = _EXP[(n - 1 - i) % 255]
        xi = _inv(x)
        den = _eval_low(dsig, xi)
        if den == 0:
            raise RsError("too many wrong bytes in a block")
        cw[i] ^= _mul(x, _div(_eval_low(omega, xi), den))
    if any(_eval(cw, _EXP[j]) for j in range(nsym)):
        raise RsError("too many wrong bytes in a block")
    return cw[:n - nsym]


def coded_len(n, nsym=NSYM):
    k = 255 - nsym
    full, rem = divmod(n, k)
    return full * 255 + (rem + nsym if rem else 0)


def encode(data, nsym=NSYM):
    k = 255 - nsym
    data = bytes(data)
    out = bytearray()
    for i in range(0, len(data), k):
        out += bytes(_encode_block(data[i:i + k], nsym))
    return bytes(out)


def decode(coded, n, nsym=NSYM):
    coded = bytes(coded)
    if len(coded) != coded_len(n, nsym):
        raise RsError("coded length %d does not match %d data bytes" % (len(coded), n))
    out = bytearray()
    for i in range(0, len(coded), 255):
        out += bytes(_decode_block(coded[i:i + 255], nsym))
    return bytes(out)

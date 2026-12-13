"""T2: cross-back-end agreement; FIPS 203 sizes; same public key from the same 64-byte seed;
cross-decapsulation both ways (768 / 1024)."""
import pytest
from key_layer import FIPS203_SIZES
from key_layer import pure_backend as P
from key_layer.selector import select_backend
from backends_util import AVAILABLE, need


@pytest.mark.parametrize("level", [512, 768, 1024])
def test_t2_fips203_sizes_every_backend(level):
    for b in AVAILABLE.values():
        if level in b.levels:
            ek, dk = b.keygen(level)
            ct, ss = b.encaps(ek)
            assert (len(ek), len(ct), len(ss)) == (FIPS203_SIZES[level][0], FIPS203_SIZES[level][2], 32)


@pytest.mark.parametrize("level", [768, 1024])
def test_t2_same_public_key_from_same_seed_pure_vs_openssl(level):
    need("openssl")
    from cryptography.hazmat.primitives.asymmetric import mlkem
    d, z = bytes(range(32)), bytes(range(32, 64))
    ek_pure, _ = P.pure_keygen(level, d, z)
    cls = mlkem.MLKEM768PrivateKey if level == 768 else mlkem.MLKEM1024PrivateKey
    assert cls.from_seed_bytes(d + z).public_key().public_bytes_raw() == ek_pure


@pytest.mark.parametrize("level", [768, 1024])
def test_t2_cross_decapsulation_pure_vs_openssl(level):
    o = need("openssl")
    p = select_backend("pure-python", level)
    ek_o, seed = o.keygen(level)
    ct, ss = p.encaps(ek_o)                      # pure encaps -> OpenSSL decaps
    assert o.decaps(seed, ct) == ss
    ek_p, dk_p = p.keygen(level)
    ct, ss = o.encaps(ek_p)                      # OpenSSL encaps -> pure decaps
    assert p.decaps(dk_p, ct) == ss


@pytest.mark.parametrize("level", [768, 1024])
def test_t2_cross_decapsulation_liboqs_vs_pure(level):
    l = need("liboqs")
    p = select_backend("pure-python", level)
    ek_p, dk_p = p.keygen(level)                 # same FIPS 203 key format on both sides
    ct, ss = l.encaps(ek_p)
    assert p.decaps(dk_p, ct) == ss and l.decaps(dk_p, ct) == ss
    ek_l, dk_l = l.keygen(level)
    ct, ss = p.encaps(ek_l)
    assert l.decaps(dk_l, ct) == ss and p.decaps(dk_l, ct) == ss


@pytest.mark.parametrize("level", [768, 1024])
def test_t2_cross_decapsulation_liboqs_vs_openssl(level):
    l, o = need("liboqs"), need("openssl")
    ek_o, seed = o.keygen(level)
    ct, ss = l.encaps(ek_o)
    assert o.decaps(seed, ct) == ss
    ek_l, dk_l = l.keygen(level)
    ct, ss = o.encaps(ek_l)
    assert l.decaps(dk_l, ct) == ss

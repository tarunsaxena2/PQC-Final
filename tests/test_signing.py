import pytest
from key_layer import signing as S
from key_layer.selector import select_backend

pytestmark = pytest.mark.skipif(not S.available(), reason="liboqs ML-DSA-65 is not available")


def _ek(level=768):
    return select_backend("auto", level).keygen(level)[0]


def test_sign_verify_roundtrip():
    vk, sk = S.generate_signing_keys()
    ek = _ek()
    sig = S.sign_ek(sk, ek, 768)
    assert S.verify_ek(vk, ek, 768, sig)


def test_substituted_ek_is_rejected():
    vk, sk = S.generate_signing_keys()
    ek, attacker_ek = _ek(), _ek()
    sig = S.sign_ek(sk, ek, 768)
    assert ek != attacker_ek
    assert not S.verify_ek(vk, attacker_ek, 768, sig)


def test_tampered_signature_and_wrong_level_and_wrong_key():
    vk, sk = S.generate_signing_keys()
    vk2, _ = S.generate_signing_keys()
    ek = _ek()
    sig = S.sign_ek(sk, ek, 768)
    bad = bytearray(sig); bad[10] ^= 1
    assert not S.verify_ek(vk, ek, 768, bytes(bad))
    assert not S.verify_ek(vk, ek, 1024, sig)           # bound to the level
    assert not S.verify_ek(vk2, ek, 768, sig)           # other verification key
    assert not S.verify_ek(vk, ek, 768, b"short")       # garbage input does not raise


def test_attacker_signature_passes_only_with_attacker_key():
    vk, sk = S.generate_signing_keys()
    avk, ask = S.generate_signing_keys()
    atk_ek = _ek()
    forged = S.sign_ek(ask, atk_ek, 768)
    assert not S.verify_ek(vk, atk_ek, 768, forged)     # sender trusts the receiver's key, so rejected
    assert S.verify_ek(avk, atk_ek, 768, forged)        # valid only for the attacker's own key
    assert S.fingerprint(vk) != S.fingerprint(avk)      # the fingerprint comparison exposes the swap


def test_fingerprint_shape():
    vk, _ = S.generate_signing_keys()
    fp = S.fingerprint(vk)
    assert len(fp.split("-")) == 8 and all(len(x) == 4 for x in fp.split("-"))

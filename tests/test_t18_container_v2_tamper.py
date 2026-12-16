import os

import pytest

import container_v2 as v2
from helpers_v2 import MODES, fake_signer, fake_verifier, make_message, receive


@pytest.mark.parametrize("mode", MODES)
def test_every_bit_flip_in_the_key_blob_is_rejected(mode):
    m = make_message(os.urandom(100), mode)
    for i in range(len(m["wire"]) * 8):
        bad = bytearray(m["wire"])
        bad[i // 8] ^= 1 << (i % 8)
        with pytest.raises(v2.ContainerError):
            receive(m, wire=bytes(bad))


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_every_bit_flip_in_the_sealed_block_is_rejected(mode, signed):
    key = os.urandom(32)
    m = make_message(os.urandom(40), mode, 2, fake_signer(key, 64) if signed else None)
    verify = fake_verifier(key, 64) if signed else None
    for i in range(len(m["sealed"]) * 8):         # nonce, ciphertext (incl. the signature region) and tag
        bad = bytearray(m["sealed"])
        bad[i // 8] ^= 1 << (i % 8)
        with pytest.raises(v2.ContainerError):
            receive(m, sealed=bytes(bad), verify=verify)


@pytest.mark.parametrize("mode", MODES)
def test_wrong_key_wrong_receiver_wrong_level(mode):
    m = make_message(os.urandom(64), mode)
    with pytest.raises(v2.ContainerError):
        receive(m, candidates=[(mode, os.urandom(32), m["k_perm"])])
    with pytest.raises(v2.ContainerError):
        receive(m, ek=os.urandom(1184))
    for level in (1, 3):
        with pytest.raises(v2.ContainerError):
            receive(m, level=level)


def test_right_key_but_wrong_mode_candidate_is_rejected():
    m = make_message(os.urandom(64), v2.MODE_PQC)
    with pytest.raises(v2.ContainerError):
        receive(m, candidates=[(v2.MODE_HYBRID_QKDSIM, m["k_aes"], m["k_perm"])])


def test_trial_finds_the_right_candidate():
    m = make_message(os.urandom(64), v2.MODE_HYBRID_QKDSIM)
    candidates = [(v2.MODE_PQC, os.urandom(32), os.urandom(16)),
                  (v2.MODE_HYBRID_X25519, os.urandom(32), os.urandom(16)),
                  (v2.MODE_HYBRID_QKDSIM, m["k_aes"], m["k_perm"])]
    assert receive(m, candidates=candidates).payload == m["payload"]


def test_generic_failures_share_one_message():
    m = make_message(os.urandom(64))
    messages = set()
    for kwargs in ({"candidates": [(m["mode"], os.urandom(32), m["k_perm"])]},   # wrong key
                   {"sealed": m["sealed"][:-1]},                                    # truncated sealed block
                   {"wire": m["wire"][:-1]},                                        # truncated key blob
                   {"ek": os.urandom(1184)}):                                       # wrong receiver key
        with pytest.raises(v2.ContainerError) as e:
            receive(m, **kwargs)
        messages.add(str(e.value))
    assert len(messages) == 1


def test_wrong_pinned_key_is_a_signature_error():
    key = os.urandom(32)
    m = make_message(b"hello" * 10, signer=fake_signer(key))
    with pytest.raises(v2.SignatureError) as e:
        receive(m, verify=fake_verifier(os.urandom(32)), require=True)
    assert isinstance(e.value, v2.ContainerError) and str(e.value) != v2._FAIL


def test_verification_required_but_message_is_unsigned():
    m = make_message(b"hello")
    with pytest.raises(v2.SignatureError):
        receive(m, verify=fake_verifier(os.urandom(32)), require=True)


def test_signed_message_without_a_verifier_is_reported_unverified():
    m = make_message(b"hello", signer=fake_signer(os.urandom(32)))
    res = receive(m)
    assert res.signed and not res.verified and res.payload == b"hello"


def test_signature_is_bound_to_the_receiver():
    key = os.urandom(32)
    m1 = make_message(b"payload", signer=fake_signer(key))
    blob1 = v2.read_blob(m1["wire"], m1["ek"], 2, 10 ** 7)
    sig = v2.open_sealed(m1["sealed"], m1["k_aes"], blob1, m1["mode"]).signature
    # receiver 1 re-seals the same payload and signature for receiver 2
    ek2, k2, kp2 = os.urandom(1184), os.urandom(32), os.urandom(16)
    wire2, sealed2 = v2.pack_v2(b"payload", k2, 2, v2.MODE_PQC, os.urandom(1088), ek2, signer=lambda msg: sig)
    m2 = {"ek": ek2, "k_aes": k2, "k_perm": kp2, "level": 2, "mode": v2.MODE_PQC, "wire": wire2, "sealed": sealed2}
    with pytest.raises(v2.SignatureError):
        receive(m2, verify=fake_verifier(key), require=True)
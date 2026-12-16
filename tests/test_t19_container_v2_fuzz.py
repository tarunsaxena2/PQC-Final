import os
import random

import pytest

import container_v2 as v2
from helpers_v2 import MODES, fake_signer, fake_verifier, forge, make_message, receive

SEED = 2026          # recorded in the report with the results


@pytest.mark.parametrize("mode", MODES)
def test_random_input_fails_cleanly(mode):
    rng = random.Random(SEED + mode)
    m = make_message(b"x" * 50, mode)
    n = v2.blob_len(2)
    for _ in range(1500):                                         # random key blob and random sealed block
        with pytest.raises(v2.ContainerError):
            receive(m, wire=rng.randbytes(n), sealed=rng.randbytes(rng.choice([0, 1, 37, 38, 39, 100, 1000])),
                    max_sealed=60000)
    for _ in range(500):                                          # valid length field, random sealed block
        sealed = rng.randbytes(rng.choice([38, 39, 100, 1000]))
        plain = rng.randbytes(n - 4) + len(sealed).to_bytes(4, "big")
        wire = v2._xor(plain, v2._mask(m["ek"], n))
        with pytest.raises(v2.ContainerError):
            receive(m, wire=wire, sealed=sealed, max_sealed=60000)


@pytest.mark.parametrize("mode", MODES)
def test_truncated_and_extended_input(mode):
    m = make_message(os.urandom(64), mode)
    for k in range(len(m["wire"])):
        with pytest.raises(v2.ContainerError):
            receive(m, wire=m["wire"][:k])
    with pytest.raises(v2.ContainerError):
        receive(m, wire=m["wire"] + b"\x00")
    for k in range(len(m["sealed"])):
        with pytest.raises(v2.ContainerError):
            receive(m, sealed=m["sealed"][:k])
    with pytest.raises(v2.ContainerError):
        receive(m, sealed=m["sealed"] + b"\x00")


def test_huge_or_tiny_length_field_is_rejected_before_any_read():
    m = make_message(b"x", v2.MODE_PQC)
    n = v2.blob_len(2)
    for value in (0xFFFFFFFF, 2 ** 31, 60001, 0, 37):
        plain = bytes(n - 4) + value.to_bytes(4, "big")
        wire = v2._xor(plain, v2._mask(m["ek"], n))
        with pytest.raises(v2.ContainerError):
            v2.read_blob(wire, m["ek"], 2, 60000)


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_random_bit_flips_of_valid_containers_are_rejected(mode, signed):
    rng = random.Random(SEED + 10 * mode + signed)
    key = os.urandom(32)
    m = make_message(os.urandom(200), mode, 2, fake_signer(key, 64) if signed else None)
    verify = fake_verifier(key, 64) if signed else None
    wl, sl = len(m["wire"]), len(m["sealed"])
    for _ in range(300):
        flips = rng.sample(range((wl + sl) * 8), rng.randint(1, 8))        # distinct positions
        wire, sealed = bytearray(m["wire"]), bytearray(m["sealed"])
        for p in flips:
            buf, bit = (wire, p) if p < wl * 8 else (sealed, p - wl * 8)
            buf[bit // 8] ^= 1 << (bit % 8)
        with pytest.raises(v2.ContainerError):
            receive(m, wire=bytes(wire), sealed=bytes(sealed), verify=verify, require=signed)


def _pt(version=2, mode=0, flags=0, reserved=0, sig=b"", sig_len=None, payload=b"hello", payload_len=None, tail=b""):
    sl = len(sig) if sig_len is None else sig_len
    pl = len(payload) if payload_len is None else payload_len
    return bytes([version, mode, flags, reserved]) + sl.to_bytes(2, "big") + sig + pl.to_bytes(4, "big") + payload + tail


@pytest.mark.parametrize("mode", MODES)
def test_malformed_plaintext_is_rejected_even_with_a_valid_tag(mode):
    m = make_message(b"x", mode)
    wire, sealed = forge(m, _pt(mode=mode))
    assert receive(m, wire=wire, sealed=sealed).payload == b"hello"          # control: the forge helper works
    other = (mode + 1) % 3
    bad_plaintexts = [
        _pt(mode=mode, version=1), _pt(mode=other), _pt(mode=mode, reserved=1), _pt(mode=mode, flags=2),
        _pt(mode=mode, flags=1),                                              # signed flag but no signature
        _pt(mode=mode, sig=b"s" * 10),                                        # signature but flag not set
        _pt(mode=mode, flags=1, sig_len=0xFFFF),                              # signature length beyond the data
        _pt(mode=mode, payload_len=1000), _pt(mode=mode, payload_len=2),      # payload length wrong
        _pt(mode=mode, tail=b"extra"), b"\x02", b"",
    ]
    for pt in bad_plaintexts:
        wire, sealed = forge(m, pt)
        with pytest.raises(v2.ContainerError):
            receive(m, wire=wire, sealed=sealed)
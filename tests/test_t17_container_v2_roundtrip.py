import os

import pytest

import container_v2 as v2
from helpers_v2 import MODES, fake_signer, fake_verifier, make_message, receive

SIZES = [0, 1, 15, 16, 17, 1024 * 1024]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("n", SIZES)
def test_round_trip(mode, signed, n, tmp_path):
    key = os.urandom(32)
    payload = os.urandom(n)
    m = make_message(payload, mode, 2, fake_signer(key) if signed else None)
    blob_file = tmp_path / "blob.bin"                 # ct-file transport: the key blob goes through a file
    blob_file.write_bytes(m["wire"])
    res = receive(m, wire=blob_file.read_bytes(), verify=fake_verifier(key) if signed else None, require=signed)
    assert res.payload == payload and res.signed == signed and res.verified == signed


@pytest.mark.parametrize("level", [1, 2, 3])
@pytest.mark.parametrize("mode", [v2.MODE_PQC, v2.MODE_HYBRID_QKDSIM])
def test_all_levels_for_non_x25519_modes(level, mode):
    m = make_message(os.urandom(300), mode, level)
    assert receive(m).payload == m["payload"]


def test_sizes_match_the_spec_and_do_not_show_the_mode():
    key = os.urandom(32)
    wire_sizes, sealed_sizes = set(), set()
    for mode in MODES:
        m = make_message(b"x" * 100, mode, 2, fake_signer(key))
        wire_sizes.add(len(m["wire"]))
        sealed_sizes.add(len(m["sealed"]))
    assert wire_sizes == {v2.blob_len(2)} == {1124}
    assert sealed_sizes == {v2.sealed_len_for(3309, 100)}


def test_x25519_key_slot_is_carried_and_level_2_only():
    m = make_message(b"hello", v2.MODE_HYBRID_X25519)
    assert v2.read_blob(m["wire"], m["ek"], 2, 10 ** 6).slot32 == m["slot"]
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(32), 1, v2.MODE_HYBRID_X25519, os.urandom(768), os.urandom(800), slot32=os.urandom(32))
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(32), 2, v2.MODE_HYBRID_X25519, os.urandom(1088), os.urandom(1184))


def test_bad_inputs_are_rejected_when_packing():
    ek, ct = os.urandom(1184), os.urandom(1088)
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(16), 2, v2.MODE_PQC, ct, ek)                       # AES-128 key
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(32), 2, v2.MODE_PQC, ct[:-1], ek)                  # wrong ciphertext length
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(32), 2, 9, ct, ek)                                 # unknown mode
    with pytest.raises(v2.ContainerError):
        v2.pack_v2(b"x", os.urandom(32), 2, v2.MODE_PQC, ct, ek, signer=lambda m: b"s" * (v2.MAX_SIG_LEN + 1))


def test_wire_bytes_hide_the_old_fixed_patterns():
    # With an all-zero ciphertext and a typical X25519 key (top bit clear), the unmasked blob would show fixed
    # patterns: leading zero bytes of the length field and a clear top bit. The mask must hide them.
    lead_bytes, top_bits = set(), 0
    for _ in range(200):
        ek = os.urandom(1184)
        slot = os.urandom(31) + bytes([0x40])                     # last byte 0x40: top bit clear
        wire, _ = v2.pack_v2(b"x" * 50, os.urandom(32), 2, v2.MODE_HYBRID_X25519, bytes(1088), ek, slot32=slot)
        lead_bytes.add(wire[1088 + 32])                           # first byte of the length field (0 when unmasked)
        top_bits += wire[1088 + 31] >> 7
    assert len(lead_bytes) > 90 and 60 < top_bits < 140
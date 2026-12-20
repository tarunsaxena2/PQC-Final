"""Contract test: a stand-in key layer that mirrors Vaibhav's handoff API. The real key layer is exercised by
the facade tests (tests/test_tool_cli_cv2.py) and by the key-layer tests."""
import hashlib
import os
import sys
import types

import pytest

import container_v2 as v2
import container_v2_glue as glue
from helpers_v2 import fake_signer, fake_verifier

ALL = []


class KeyLayerError(Exception):
    pass


class DkStorageError(KeyLayerError):
    pass


class QkdKeyFileError(KeyLayerError):
    pass


class FakeKeys:
    def __init__(self, mode, ct):
        self.k_aes = bytearray(hashlib.sha256(b"A" + mode.encode() + ct).digest())
        self.k_perm = bytearray(hashlib.sha256(b"P" + mode.encode() + ct).digest()[:16])
        self.zeroised = False
        ALL.append(self)

    def pair(self):
        return bytes(self.k_aes), bytes(self.k_perm)

    def zeroise(self):
        self.k_aes[:] = bytes(32)
        self.k_perm[:] = bytes(16)
        self.zeroised = True


def build_fake():
    mod = types.ModuleType("key_layer")
    mod.KeyLayerError, mod.DkStorageError, mod.QkdKeyFileError = KeyLayerError, DkStorageError, QkdKeyFileError

    def sender_session_keys(ek_path, mode=None, qkd_keyfile=None, backend='auto'):
        mode = mode or ("hybrid-x25519" if "hybrid" in str(ek_path) else "pqc")
        ct = os.urandom(1088 + (32 if mode == "hybrid-x25519" else 0))
        return ct, FakeKeys(mode, ct), mode

    def receiver_candidate_keys(dk_path, passphrase, ct, qkd_keyfile=None, backend='auto'):
        if passphrase != "pw":
            raise DkStorageError("wrong passphrase or damaged key file")
        if "hybrid" in str(dk_path):
            if len(ct) != 1120:
                raise KeyLayerError("bad ciphertext length")
            modes = ["hybrid-x25519"]
        else:
            if len(ct) not in (768, 1088, 1568):
                raise KeyLayerError("bad ciphertext length")
            modes = ["pqc"] + (["hybrid-qkdsim"] if qkd_keyfile else [])
        return {m: FakeKeys(m, ct) for m in modes}

    mod.sender_session_keys, mod.receiver_candidate_keys = sender_session_keys, receiver_candidate_keys
    return mod


@pytest.fixture
def kl(monkeypatch):
    ALL.clear()
    mod = build_fake()
    monkeypatch.setitem(sys.modules, "key_layer", mod)
    return mod


CASES = [("receiver_hybrid.ek", "receiver_hybrid.dk", None, "hybrid-x25519"),
         ("receiver_plain.ek", "receiver_plain.dk", None, "pqc"),
         ("receiver_plain.ek", "receiver_plain.dk", "sim.key", "hybrid-qkdsim")]


def reader_for(k_perm, sealed):
    store = {k_perm: sealed}
    return lambda kp, n: store.get(kp, os.urandom(n))


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("ek_path,dk_path,qkd,mode", CASES)
def test_round_trip_through_the_glue(kl, ek_path, dk_path, qkd, mode, signed):
    ek, payload, key = os.urandom(1184), os.urandom(500), os.urandom(32)
    wire, sealed, k_perm = glue.seal(payload, ek, ek_path, qkd, mode, fake_signer(key) if signed else None)
    res = glue.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, dk_path, "pw", qkd,
                              fake_verifier(key) if signed else None, signed)
    assert res.payload == payload and res.verified == signed
    assert ALL and all(k.zeroised for k in ALL)


@pytest.mark.parametrize("ek_path,dk_path", [("receiver_hybrid.ek", "receiver_hybrid.dk"),
                                              ("receiver_plain.ek", "receiver_plain.dk")])
def test_default_mode_follows_the_key_file(kl, ek_path, dk_path):
    ek, payload = os.urandom(1184), b"default mode"
    wire, sealed, k_perm = glue.seal(payload, ek, ek_path)
    assert glue.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, dk_path, "pw").payload == payload


def test_split_session_ct():
    assert glue.split_session_ct(bytes(1120), "hybrid-x25519") == (2, bytes(1088), bytes(32))
    assert glue.split_session_ct(bytes(768), "pqc") == (1, bytes(768), None)
    for ct, mode in ((bytes(1088), "hybrid-x25519"), (bytes(1120), "pqc"), (b"", "pqc")):
        with pytest.raises(v2.ContainerError):
            glue.split_session_ct(ct, mode)


def test_wrong_passphrase_is_not_hidden_as_damage(kl):
    ek = os.urandom(1184)
    wire, sealed, k_perm = glue.seal(b"x", ek, "receiver_plain.ek")
    with pytest.raises(kl.DkStorageError):
        glue.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, "receiver_plain.dk", "wrong")


def test_qkdsim_without_the_key_file_fails_cleanly(kl):
    ek = os.urandom(1184)
    wire, sealed, k_perm = glue.seal(b"secret", ek, "receiver_plain.ek", "sim.key", "hybrid-qkdsim")
    with pytest.raises(v2.ContainerError):
        glue.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, "receiver_plain.dk", "pw", None)


def test_tampered_key_blob_is_rejected(kl):
    ek = os.urandom(1184)
    wire, sealed, k_perm = glue.seal(b"secret", ek, "receiver_hybrid.ek")
    for i in (0, 500, 1090, 1100, 1123):
        bad = bytearray(wire)
        bad[i] ^= 1
        with pytest.raises(v2.ContainerError):
            glue.open_container(bytes(bad), reader_for(k_perm, sealed), ek, 2, 10 ** 6, "receiver_hybrid.dk", "pw")
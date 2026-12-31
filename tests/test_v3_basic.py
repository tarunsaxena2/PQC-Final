import os

import pytest

import container_v2 as v2
import container_v3 as v3
from helpers_v3 import MODES, NOW, fake_signer, fake_verifier, make_message, receive


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_round_trip_and_fields(mode, signed):
    key, mid, payload = os.urandom(32), os.urandom(16), os.urandom(333)
    m = make_message(payload, mode, 2, fake_signer(key) if signed else None, msg_id=mid)
    res = receive(m, verify=fake_verifier(key) if signed else None, require=signed)
    assert res.payload == payload and res.verified == signed
    assert res.timestamp == NOW and res.msg_id == mid


def test_sizes_match_the_spec():
    key = os.urandom(32)
    for signer, size in ((None, 0), (fake_signer(key), 3309)):
        m = make_message(b"x" * 100, v3.MODE_PQC, 2, signer)
        assert len(m["wire"]) == 1124
        assert len(m["sealed"]) == v3.sealed_len_for(size, 100) == 62 + size + 100
        assert len(m["wire"]) + len(m["sealed"]) - 100 == v3.overhead(2, size)
    assert v3.overhead(2) == 1186 and v3.overhead(2, 3309) == 4495


def test_same_message_is_rejected_the_second_time(tmp_path):
    m = make_message(b"hello")
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    res = receive(m, guard=guard)
    guard.commit(res.msg_id, res.timestamp, NOW)
    with pytest.raises(v3.ReplayError):
        receive(m, guard=guard)
    with pytest.raises(v3.ReplayError):
        guard.commit(res.msg_id, res.timestamp, NOW)


def test_id_is_saved_only_after_all_checks_pass(tmp_path):
    key = os.urandom(32)
    m = make_message(b"hello", signer=fake_signer(key))
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    with pytest.raises(v3.SignatureError):
        receive(m, guard=guard, verify=fake_verifier(os.urandom(32)), require=True)
    assert guard.count() == 0
    res = receive(m, guard=guard, verify=fake_verifier(key), require=True)
    assert guard.count() == 0                      # checking alone records nothing
    guard.commit(res.msg_id, res.timestamp, NOW)
    assert guard.count() == 1


def test_store_belongs_to_one_receiver_key(tmp_path):
    p = tmp_path / "seen.db"
    v3.ReplayGuard(p, os.urandom(1184))
    with pytest.raises(v3.ReplayStoreError):
        v3.ReplayGuard(p, os.urandom(1184))


def test_damaged_store_fails_closed(tmp_path):
    p = tmp_path / "seen.db"
    p.write_bytes(os.urandom(4096))
    with pytest.raises(v3.ReplayStoreError):
        v3.ReplayGuard(p, os.urandom(1184))


def test_v2_files_are_not_accepted_by_v3():
    ek, k_aes = os.urandom(1184), os.urandom(32)
    wire, sealed = v2.pack_v2(b"hello", k_aes, 2, v2.MODE_PQC, os.urandom(1088), ek)
    with pytest.raises(v3.ContainerError):
        blob = v3.read_blob(wire, ek, 2, 10 ** 7)
        v3.open_sealed(sealed, k_aes, blob, v3.MODE_PQC)


def test_blob_mask_depends_on_the_mask_seed():
    m = make_message(b"hello", mask_seed=b"A" * 32)
    assert receive(m).payload == b"hello"
    with pytest.raises(v3.ContainerError):
        receive(m, mask_seed=b"B" * 32)
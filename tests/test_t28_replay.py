import os
from concurrent.futures import ThreadPoolExecutor

import pytest

import container_v3 as v3
from helpers_v3 import MODES, NOW, fake_signer, fake_verifier, make_message, receive


def accept(m, guard, **kw):
    """What the facade does: all checks (read only), then the atomic commit after writing the output."""
    res = receive(m, guard=guard, **kw)
    guard.commit(res.msg_id, res.timestamp, NOW)
    return res


@pytest.mark.parametrize("signed", [False, True])
@pytest.mark.parametrize("mode", MODES)
def test_same_file_delivered_twice(tmp_path, mode, signed):
    key = os.urandom(32)
    m = make_message(os.urandom(200), mode, 2, fake_signer(key) if signed else None)
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    verify = fake_verifier(key) if signed else None
    assert accept(m, guard, verify=verify, require=signed).payload == m["payload"]
    with pytest.raises(v3.ReplayError):
        receive(m, guard=guard, verify=verify, require=signed)


def test_second_delivery_after_a_restart(tmp_path):
    m = make_message(b"hello")
    accept(m, v3.ReplayGuard(tmp_path / "seen.db", m["ek"]))
    with pytest.raises(v3.ReplayError):                        # a new guard object on the same file
        receive(m, guard=v3.ReplayGuard(tmp_path / "seen.db", m["ek"]))


def test_a_tampered_copy_does_not_burn_the_id(tmp_path):
    m = make_message(b"hello")
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    bad = bytearray(m["sealed"])
    bad[20] ^= 1
    with pytest.raises(v3.ContainerError):
        receive(m, sealed=bytes(bad), guard=guard)
    assert guard.count() == 0
    accept(m, guard)                                            # the genuine file still works once


def test_a_failed_signature_does_not_burn_the_id(tmp_path):
    key = os.urandom(32)
    m = make_message(b"hello", signer=fake_signer(key))
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    with pytest.raises(v3.SignatureError):
        receive(m, guard=guard, verify=fake_verifier(os.urandom(32)), require=True)
    assert guard.count() == 0
    accept(m, guard, verify=fake_verifier(key), require=True)


def test_two_threads_racing_only_one_wins(tmp_path):
    ek = os.urandom(1184)
    guard = v3.ReplayGuard(tmp_path / "seen.db", ek)
    mid = os.urandom(16)

    def attempt(_):
        try:
            guard.commit(mid, NOW, NOW)
            return "ok"
        except v3.ReplayError:
            return "replay"

    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(attempt, range(16)))
    assert results.count("ok") == 1 and results.count("replay") == 15


def test_message_ids_do_not_repeat():
    ids = {receive(make_message(b"x")).msg_id for _ in range(2000)}
    assert len(ids) == 2000 and all(len(i) == 16 for i in ids)
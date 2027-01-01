import os

import container_v3 as v3
from helpers_v3 import NOW, make_message, receive


def test_forget_allows_a_retry_after_a_failed_write(tmp_path):
    m = make_message(b"hello")
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    res = receive(m, guard=guard)
    guard.commit(res.msg_id, res.timestamp, NOW)
    guard.forget(res.msg_id)                          # the output file could not be written
    assert guard.count() == 0
    res2 = receive(m, guard=guard)                    # the same message can be tried again
    guard.commit(res2.msg_id, res2.timestamp, NOW)
    assert guard.count() == 1


def test_forget_of_an_unknown_id_is_harmless(tmp_path):
    ek = os.urandom(1184)
    guard = v3.ReplayGuard(tmp_path / "seen.db", ek)
    guard.forget(os.urandom(16))
    assert guard.count() == 0


def test_forget_removes_only_that_id(tmp_path):
    ek = os.urandom(1184)
    guard = v3.ReplayGuard(tmp_path / "seen.db", ek)
    a, b = os.urandom(16), os.urandom(16)
    guard.commit(a, NOW, NOW)
    guard.commit(b, NOW, NOW)
    guard.forget(a)
    assert guard.count() == 1 and guard.seen(b) and not guard.seen(a)
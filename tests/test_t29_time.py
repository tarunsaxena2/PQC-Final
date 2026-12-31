import os

import pytest

import container_v3 as v3
from helpers_v3 import NOW, fake_signer, fake_verifier, forge, make_message, receive


def test_expiry_boundaries():
    m = make_message(b"hello", now=NOW)
    assert receive(m, now=NOW + v3.MAX_AGE_SECONDS).payload == b"hello"
    with pytest.raises(v3.ExpiredError):
        receive(m, now=NOW + v3.MAX_AGE_SECONDS + 1)


def test_future_boundaries():
    assert receive(make_message(b"hello", now=NOW + v3.MAX_FUTURE_SECONDS), now=NOW).payload == b"hello"
    with pytest.raises(v3.FutureError):
        receive(make_message(b"hello", now=NOW + v3.MAX_FUTURE_SECONDS + 1), now=NOW)


def test_limits_are_configurable():
    m = make_message(b"hello", now=NOW)
    with pytest.raises(v3.ExpiredError):
        receive(m, now=NOW + 61, max_age=60)


@pytest.mark.parametrize("ts,exc", [(0, v3.ExpiredError), (2 ** 64 - 1, v3.FutureError)])
def test_extreme_timestamps_from_a_buggy_sender(ts, exc):
    m = make_message(b"x")
    pt = (bytes([3, 0, 0, 0]) + (0).to_bytes(2, "big") + ts.to_bytes(8, "big") + os.urandom(16)
          + (1).to_bytes(4, "big") + b"x")
    wire, sealed = forge(m, pt)
    with pytest.raises(exc):
        receive(m, wire=wire, sealed=sealed)


def test_every_bit_flip_in_the_time_and_id_fields_fails_the_tag():
    m = make_message(b"hello world")
    start = v3.NONCE_LEN + 6                                   # the timestamp starts at plaintext offset 6
    for byte in range(start, start + v3.TIME_LEN + v3.ID_LEN):
        for bit in range(8):
            bad = bytearray(m["sealed"])
            bad[byte] ^= 1 << bit
            with pytest.raises(v3.ContainerError) as e:
                receive(m, sealed=bytes(bad))
            assert not isinstance(e.value, (v3.ExpiredError, v3.FutureError, v3.ReplayError))


def test_refreshing_the_time_or_the_id_breaks_the_signature():
    key = os.urandom(32)
    verify = fake_verifier(key)
    m = make_message(b"payload", signer=fake_signer(key), now=NOW)
    blob = v3.read_blob(m["wire"], m["ek"], 2, 10 ** 7)
    first = v3.open_sealed(m["sealed"], m["k_aes"], blob, m["mode"])
    same = dict(ek=m["ek"], kem_ct=m["kem_ct"], slot=blob.slot32, signer=lambda msg: first.signature)
    control = make_message(b"payload", now=NOW, msg_id=first.msg_id, **same)             # nothing changed: must verify
    assert receive(control, verify=verify, require=True).verified
    fresh_time = make_message(b"payload", now=NOW + 3600, msg_id=first.msg_id, **same)    # attacker refreshes the time
    with pytest.raises(v3.SignatureError):
        receive(fresh_time, verify=verify, require=True, now=NOW + 3600)
    fresh_id = make_message(b"payload", now=NOW, msg_id=os.urandom(16), **same)           # attacker swaps the id
    with pytest.raises(v3.SignatureError):
        receive(fresh_id, verify=verify, require=True)


def test_old_ids_are_pruned_but_old_messages_stay_refused(tmp_path):
    m = make_message(b"hello", now=NOW)
    guard = v3.ReplayGuard(tmp_path / "seen.db", m["ek"])
    res = receive(m, guard=guard)
    guard.commit(res.msg_id, res.timestamp, NOW)
    later = NOW + v3.MAX_AGE_SECONDS + v3.MAX_FUTURE_SECONDS + 10
    r2 = receive(make_message(b"other", now=later, ek=m["ek"]), guard=guard, now=later)
    guard.commit(r2.msg_id, r2.timestamp, later)                # this commit prunes the old id
    assert guard.count() == 1
    with pytest.raises(v3.ExpiredError):                        # the old message is refused anyway: it is expired
        receive(m, guard=guard, now=later)
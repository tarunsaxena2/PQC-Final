"""Container v3 through the glue, with the stand-in key layer from test_v2_glue_contract.py.
If this fails with a TypeError about 'backend', add backend='auto' to the stand-in functions there."""
import os

import pytest

import container_v3 as v3
import container_v3_glue as glue3
from helpers_v2 import fake_signer, fake_verifier
from helpers_v3 import NOW
from test_v2_glue_contract import CASES, kl, reader_for   # noqa: F401 (kl is a fixture)


@pytest.mark.parametrize("ek_path,dk_path,qkd,mode", CASES)
def test_replay_is_refused_through_the_glue(kl, tmp_path, ek_path, dk_path, qkd, mode):
    ek, payload, key = os.urandom(1184), os.urandom(400), os.urandom(32)
    wire, sealed, k_perm = glue3.seal(payload, ek, ek_path, qkd, mode, fake_signer(key), now=NOW)
    guard = v3.ReplayGuard(tmp_path / "seen.db", ek)
    args = (wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, dk_path, "pw", qkd, fake_verifier(key), True)
    res = glue3.open_container(*args, guard=guard, now=NOW)
    guard.commit(res.msg_id, res.timestamp, NOW)
    assert res.payload == payload
    with pytest.raises(v3.ReplayError):
        glue3.open_container(*args, guard=guard, now=NOW)


def test_stego_key_is_needed_to_open_the_blob(kl):
    ek, payload, sk = os.urandom(1184), b"secret", os.urandom(32)
    wire, sealed, k_perm = glue3.seal(payload, ek, "receiver_plain.ek", stego_key=sk, now=NOW)
    ok = glue3.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, "receiver_plain.dk", "pw", stego_key=sk, now=NOW)
    assert ok.payload == payload
    for other in (os.urandom(32), None):
        with pytest.raises(v3.ContainerError):
            glue3.open_container(wire, reader_for(k_perm, sealed), ek, 2, 10 ** 6, "receiver_plain.dk", "pw", stego_key=other, now=NOW)
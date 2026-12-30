import hashlib
import hmac
import os

import pytest

import container_v3 as v3
from helpers_v3 import make_message, receive


def test_mask_seed_follows_vaibhavs_formula():
    sk, ek = os.urandom(32), os.urandom(1184)
    expect = hmac.new(sk, b"PQC-STEGO container-mask v3" + hashlib.sha256(ek).digest(), hashlib.sha256).digest()
    assert v3.derive_mask_seed(sk, ek) == expect and len(expect) == 32


def test_seed_depends_on_the_key_and_on_the_receiver():
    sk, ek = os.urandom(32), os.urandom(1184)
    assert v3.derive_mask_seed(sk, ek) != v3.derive_mask_seed(os.urandom(32), ek)
    assert v3.derive_mask_seed(sk, ek) != v3.derive_mask_seed(sk, os.urandom(1184))


def test_blob_opens_only_with_the_matching_seed():
    ek, sk = os.urandom(1184), os.urandom(32)
    seed = v3.derive_mask_seed(sk, ek)
    m = make_message(b"hello", ek=ek, mask_seed=seed)
    assert receive(m).payload == b"hello"
    for other in (v3.derive_mask_seed(os.urandom(32), ek), b""):
        with pytest.raises(v3.ContainerError):
            receive(m, mask_seed=other)
import os

import pytest

import container_v3 as v3
import container_v3_glue as glue3
from helpers_v3 import make_message


class EccError(Exception):
    pass


def test_wrong_candidate_is_a_failed_candidate_not_a_crash():
    m = make_message(b"hello")
    blob = v3.read_blob(m["wire"], m["ek"], 2, 10 ** 7)
    right, wrong = m["k_perm"], os.urandom(16)

    def fake_extract(stego, k_perm, stego_key, header_len, n, ecc=True):
        if k_perm == right:
            return m["sealed"]
        raise EccError("too many errors")

    read = glue3.body_reader(fake_extract, object(), b"k" * 32, 1124, (EccError,))
    wrong_first = [(m["mode"], os.urandom(32), wrong), (m["mode"], m["k_aes"], right)]
    assert v3.open_with_candidates(blob, wrong_first, read).payload == b"hello"
    with pytest.raises(v3.ContainerError):
        v3.open_with_candidates(blob, wrong_first[:1], read)


def test_other_errors_are_not_hidden():
    m = make_message(b"hello")
    blob = v3.read_blob(m["wire"], m["ek"], 2, 10 ** 7)

    def broken(stego, k_perm, stego_key, header_len, n, ecc=True):
        raise RuntimeError("a real bug")

    read = glue3.body_reader(broken, object(), b"k" * 32, 1124, (EccError,))
    with pytest.raises(RuntimeError):
        v3.open_with_candidates(blob, [(m["mode"], m["k_aes"], m["k_perm"])], read)
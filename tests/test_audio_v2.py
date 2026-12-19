import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from audio_layer import audio_core as A, audio_v2 as V  # noqa: E402


def clip(sec=12, rate=16000, seed=1):
    t = np.arange(rate * sec)
    return (6000 * np.sin(t / 7.0) + np.random.default_rng(seed).normal(0, 300, t.size)).astype(np.int16)


SEED, K = b"s" * 16, b"k" * 16


def test_header_seed_is_deterministic_and_key_dependent():
    assert V.header_seed(b"ek-one") == V.header_seed(b"ek-one")
    assert V.header_seed(b"ek-one") != V.header_seed(b"ek-two")
    assert len(V.header_seed(b"x")) == 16
    with pytest.raises(ValueError):
        V.header_seed(b"")


def test_roundtrip_header_and_body():
    c, h, b = clip(), os.urandom(300), os.urandom(900)
    s = V.embed_all_v2(c, h, b, K, SEED)
    assert V.extract_header_v2(s, len(h), SEED) == h
    assert V.extract_body_v2(s, K, SEED, len(h), len(b)) == b


def test_wrong_seed_does_not_find_header():
    c, h, b = clip(), os.urandom(300), os.urandom(500)
    s = V.embed_all_v2(c, h, b, K, SEED)
    assert V.extract_header_v2(s, len(h), b"t" * 16) != h
    assert V.extract_header_v2(s, len(h), SEED) == h


def test_header_is_not_at_the_fixed_first_positions():
    c, h, b = clip(), os.urandom(200), os.urandom(200)
    s = V.embed_all_v2(c, h, b, K, SEED)
    assert A.extract_header(s, len(h)) != h          # the old fixed-position reader sees noise


def test_header_and_body_positions_never_overlap():
    F = len(clip()) // A.FRAME
    hpos = V.header_positions(F, SEED, 400)
    bpos = V._body_positions(F, K, hpos)
    assert not set(hpos.tolist()) & set(bpos.tolist())
    assert len(hpos) + len(bpos) == F * A.BAND


def test_t20_oversize_payload_rejected():
    c = clip()
    cap = A.capacity(c)
    with pytest.raises(A.PayloadTooLargeError):
        V.embed_all_v2(c, os.urandom(100), os.urandom(cap), K, SEED)


def test_low_payload_policy_rejects_above_fraction_but_fits_the_clip():
    c = clip()
    cap = A.capacity(c)
    body = os.urandom(int(cap * 0.6))
    A.check_fits(c, 100, len(body))                    # it does fit ...
    with pytest.raises(V.LowPayloadPolicyError):       # ... but the policy refuses it
        V.embed_all_v2(c, os.urandom(100), body, K, SEED)
    V.embed_all_v2(c, os.urandom(100), os.urandom(int(cap * 0.4)), K, SEED)


def test_policy_message_names_numbers():
    c = clip()
    with pytest.raises(V.LowPayloadPolicyError, match="limit"):
        V.check_policy(c, 100, A.capacity(c))


def test_t21_float_and_stereo_rejected():
    with pytest.raises(V.InputValidationError, match="16-bit"):
        V.validate_clip(clip().astype(np.float32))
    with pytest.raises(V.InputValidationError, match="mono"):
        V.validate_clip(np.stack([clip(), clip()], axis=1))
    with pytest.raises(V.InputValidationError, match="short"):
        V.validate_clip(np.zeros(10, dtype=np.int16))
    assert V.validate_clip(clip()).dtype == np.int16


def test_e11_script_passes():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import e11_magic_scan as E
    assert E.main([]) == 0

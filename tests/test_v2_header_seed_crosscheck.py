import importlib
import os

import pytest

import container_v2 as v2

CANDIDATES = ("header_seed", "derive_header_seed", "_header_seed", "header_position_seed", "hdr_seed")


def _audio_seed_function():
    try:
        mod = importlib.import_module("audio_v2")
    except ImportError:
        pytest.skip("audio_v2 is not importable from tests")
    for name in CANDIDATES:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    pytest.skip("no header seed function found in audio_v2: add its name to CANDIDATES")


def test_container_and_audio_layer_derive_the_same_header_seed():
    fn = _audio_seed_function()
    for _ in range(20):
        ek = os.urandom(1184)
        assert bytes(fn(ek)) == v2.header_seed(ek)
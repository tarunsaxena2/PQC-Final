import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code" / "audio_layer"))
import pytest
import audio_stub as a # type: ignore


def test_roundtrip():
    s = a.embed_header(None, b"HDR" * 10, 1.0)
    s = a.embed_body(s, b"hello", b"k" * 16, 1.0, 30)
    assert a.extract_header(s, 1.0) == b"HDR" * 10
    assert a.extract_body(s, b"k" * 16, 1.0, 30, 5) == b"hello"


def test_too_large():
    s = a.embed_header(None, b"H", 1.0)
    with pytest.raises(a.PayloadTooLargeError):
        a.embed_body(s, b"x" * 60000, b"k" * 16, 1.0, 1)

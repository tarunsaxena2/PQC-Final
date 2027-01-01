"""F-08 at tool level: the same message is accepted once, through facade_cv2 with container v3."""
import sys
import time
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

import facade_cv2 as V  # noqa: E402
import facade_v2 as R  # noqa: E402
from key_layer.stego_key import write_stego_key  # noqa: E402
from key_layer.selector import available_backends  # noqa: E402

pytestmark = pytest.mark.skipif("liboqs" not in available_backends(), reason="needs liboqs")
PW = "tester-pass-12"


@pytest.fixture
def sent(tmp_path):
    d = tmp_path
    wavfile.write(str(d / "c.wav"), 44100, np.random.default_rng(3).normal(0, 1500, 45 * 44100).astype(np.int16))
    (d / "m.txt").write_bytes(b"only once")
    ek, dk = V.keygen(768, d, PW)
    key = V.load_stego_key(write_stego_key(d / "pair.key"))
    V.hide(d / "c.wav", d / "m.txt", ek, 768, "pqc", out=d / "s.wav", stego_key=key)

    def extract(out):
        return V.extract(d / "s.wav", dk, PW, ek=ek, out=d / out, stego_key=key)
    return d, dk, extract


def test_second_extract_is_rejected(sent):
    d, dk, extract = sent
    extract("one.txt")
    with pytest.raises(R.BadSignatureError, match="rejected"):          # exit code 3
        extract("two.txt")
    assert (d / "one.txt").read_bytes() == b"only once" and not (d / "two.txt").exists()
    assert V.default_replay_store(dk).is_file()


def test_old_message_is_rejected(sent, monkeypatch):
    d, _, extract = sent
    later = time.time() + 8 * 24 * 3600                                  # past the 7-day window
    monkeypatch.setattr(V.C3.time, "time", lambda: later)
    with pytest.raises(R.BadSignatureError, match="rejected"):
        extract("old.txt")
    assert not (d / "old.txt").exists()


def test_failed_write_does_not_use_up_the_message(sent):
    d, _, extract = sent
    with pytest.raises(OSError):                                          # temp file cannot be written
        extract("no_such_folder/o.txt")
    extract("ok.txt")
    assert (d / "ok.txt").read_bytes() == b"only once"


def test_failed_rename_gives_the_message_back(sent, monkeypatch):
    d, _, extract = sent

    def locked(*a, **k):
        raise PermissionError(13, "file is open in another program")
    with monkeypatch.context() as m:
        m.setattr(V.os, "replace", locked)
        with pytest.raises(R.FacadeError, match="not used up"):
            extract("locked.txt")
    assert not (d / "locked.txt").exists() and not list(d.glob("*.tmp"))
    extract("ok.txt")                                                    # the same message still works
    assert (d / "ok.txt").read_bytes() == b"only once"

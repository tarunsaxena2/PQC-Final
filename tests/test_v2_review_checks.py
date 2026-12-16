import os
import re
from pathlib import Path

import container_v2 as v2
from helpers_v2 import MODES, make_message

SRC = Path(v2.__file__).read_text(encoding="utf-8")
CODE = "\n".join(l for l in SRC.splitlines() if not l.strip().startswith("#"))


def test_nonces_do_not_repeat():
    nonces = {make_message(b"x")["sealed"][:v2.NONCE_LEN] for _ in range(5000)}
    assert len(nonces) == 5000


def test_embedded_bytes_contain_no_v1_magic():
    for mode in MODES:
        for _ in range(200):
            m = make_message(os.urandom(100), mode)
            assert b"PQCS" not in m["wire"] and b"PQCS" not in m["sealed"]


def test_source_scan():
    for pattern in (r"\bimport random\b", r"\bnumpy\b", r"\bprint\(", r"\.hex\(\)", r"\blogging\b"):
        assert not re.search(pattern, CODE), pattern
    assert "os.urandom" in CODE and "AESGCM" in CODE and "SignatureError" in CODE


def test_version_is_checked_after_the_tag():
    assert "pt[0] != VERSION" in CODE
import pytest
from key_layer.dk_storage import (DkStorageError, read_dk_encrypted, read_ek, restrict_acl,
                                  write_dk_encrypted, write_ek)
from key_layer import zeroise

PW = "correct horse battery"


def test_ek_roundtrip_and_errors(tmp_path):
    p = write_ek(tmp_path / "r.ek", 768, b"\x01" * 1184)
    assert read_ek(p) == (768, b"\x01" * 1184)
    with pytest.raises(DkStorageError):
        write_ek(p, 768, b"\x01" * 1184)                       # no silent overwrite
    p.write_bytes(b"junk")
    with pytest.raises(DkStorageError):
        read_ek(p)
    with pytest.raises(DkStorageError):
        read_ek(tmp_path / "missing")


def test_dk_roundtrip_wrong_passphrase_and_tamper(tmp_path):
    dk = bytes(range(256)) * 9 + bytes(96)                   # 2400 bytes
    p = write_dk_encrypted(tmp_path / "r.dk.enc", 768, dk, PW, log2n=10)
    level, out, fmt = read_dk_encrypted(p, PW)
    assert level == 768 and bytes(out) == dk and fmt == 0
    assert dk[:32] not in p.read_bytes()                     # not stored in the clear
    with pytest.raises(DkStorageError) as e1:
        read_dk_encrypted(p, "another passphrase")
    raw = bytearray(p.read_bytes())
    raw[-1] ^= 1
    p.write_bytes(bytes(raw))
    with pytest.raises(DkStorageError) as e2:
        read_dk_encrypted(p, PW)
    assert str(e1.value) == str(e2.value)                    # same plain message, no detail leak
    raw = bytearray(raw); raw[5] ^= 1                        # header is authenticated too
    p.write_bytes(bytes(raw))
    with pytest.raises(DkStorageError):
        read_dk_encrypted(p, PW)


def test_short_passphrase_refused(tmp_path):
    with pytest.raises(DkStorageError):
        write_dk_encrypted(tmp_path / "x", 768, b"k" * 2400, "short", log2n=10)


def test_returned_dk_can_be_zeroised(tmp_path):
    p = write_dk_encrypted(tmp_path / "r.dk.enc", 768, b"\x07" * 2400, PW, log2n=10)
    _, dk, _ = read_dk_encrypted(p, PW)
    assert zeroise(dk) is True and dk == bytearray(2400)


def test_restrict_acl_never_raises(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"x")
    assert restrict_acl(f) in (True, False)

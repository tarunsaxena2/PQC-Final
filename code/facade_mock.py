<<<<<<< HEAD
r"""
facade_mock.py  -  MOCK tool-layer facade, interface v2 (after Vaibhav's key-layer reply)

Public interface (same names in the real facade):

    keygen(level, out_dir, passphrase, backend="auto")            -> (ek_path, dk_path)
    hide(carrier, file, ek, level, mode, qkd_key_file=None,
         out=None, backend="auto")                                -> stego_path
    extract(stego, dk, passphrase, qkd_key_file=None,
            out=None, backend="auto")                             -> extracted_file_path
    capacity(carrier)                                             -> bytes
    backend_banner(backend="auto") / active_backend_info()        -> text / dict for console, GUI, Excel

    mode in {"pqc", "hybrid-x25519", "hybrid-qkdsim"}
    level in {512, 768, 1024}   (the header stores 1 / 2 / 3, converted only in header_level())
    backend in {"auto", "liboqs", "openssl", "pure-python"}   ("pure" is accepted and means pure-python)
    passphrase: at least 8 characters. hide() needs none (it only uses the public key).

Changes from v1: passphrase and backend arguments, level 512/768/1024 <-> header 1/2/3 in ONE place,
the shared secret is a bytearray that is wiped (zeroise_all) in a finally block, backend banner.
Still open: optional qkd_key_file and out arguments need agreement of all four members;
hybrid-x25519 header length (+32 bytes, option A) is Uday's decision and is NOT in the mock.

This is a MOCK. There is no real ML-KEM, AES, HMAC, QIM, scrypt or WAV code. The "stego file" is a plain
byte container, not audio, and the passphrase check is a simple hash, not encryption.
"""
import hashlib
=======
"""
facade_mock.py  -  MOCK tool-layer facade (Week 1, Day 2, Tarun)

Frozen interface (proposal for the Day 2 meeting):

    keygen(level, out_dir)                          -> (ek_path, dk_path)
    hide(carrier, file, ek, level, mode,
         qkd_key_file=None, out=None)               -> stego_path
    extract(stego, dk, qkd_key_file=None,
            out=None)                               -> extracted_file_path

    mode in {"pqc", "hybrid-x25519", "hybrid-qkdsim"}
    level in {512, 768, 1024}
    All paths are pathlib.Path (str accepted). All file I/O is binary.

NOTE: qkd_key_file and out are optional keyword arguments added to the plan's
signature. hybrid-qkdsim needs the simulated-QKD key file on both sides, so
this must be agreed by all four members before the interface is frozen.

This module is a MOCK. There is no real ML-KEM, AES, HMAC, QIM or WAV code.
The "stego file" is a plain byte container, not audio. It exists only so the
CLI and GUI can be built and tested before the real layers are integrated.
"""
>>>>>>> origin/main
import os
import struct
from pathlib import Path

MODES = {"pqc": 0, "hybrid-x25519": 1, "hybrid-qkdsim": 2}
MODE_NAMES = {v: k for k, v in MODES.items()}
LEVELS = (512, 768, 1024)
<<<<<<< HEAD
LEVEL_TO_HEADER = {512: 1, 768: 2, 1024: 3}          # the ONLY place where this conversion lives
HEADER_TO_LEVEL = {v: k for k, v in LEVEL_TO_HEADER.items()}
MIN_PASSPHRASE = 8
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")

MAGIC = b"MOCK"
VERSION = 2
# magic(4) version(1) level_code(1) mode(1) key_id(8) payload_len(4)
HEADER_FMT = ">4sBBB8sI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)

MOCK_CAPACITY = 51652   # stub constant from the plan (20 s clip)
=======

MAGIC = b"MOCK"
VERSION = 1
# magic(4) version(1) level(2) mode(1) key_id(8) payload_len(4)
HEADER_FMT = ">4sBHB8sI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)

# Stub constant: capacity of a 20 s clip, from the plan (51,652 B)
MOCK_CAPACITY = 51652
>>>>>>> origin/main


class FacadeError(Exception):
    """Base class for clean, user-readable errors."""


class PayloadTooLargeError(FacadeError):
    pass


class KeyMismatchError(FacadeError):
    pass


class MissingQkdKeyFileError(FacadeError):
    pass


class BadStegoFileError(FacadeError):
    pass


<<<<<<< HEAD
class WeakPassphraseError(FacadeError):
    pass


class WrongPassphraseError(FacadeError):
    pass


def header_level(level):
    if level not in LEVEL_TO_HEADER:
        raise FacadeError("level must be one of %s" % (LEVELS,))
    return LEVEL_TO_HEADER[level]


def normalize_backend(name):
    n = {"pure": "pure-python"}.get(name, name)
    if n not in BACKENDS:
        raise FacadeError("backend must be one of %s" % (BACKENDS,))
    return n


def check_passphrase(passphrase):
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise WeakPassphraseError("The passphrase must be at least %d characters." % MIN_PASSPHRASE)


def zeroise_all(*buffers):
    """Overwrite bytearrays with zeros (best effort in Python)."""
    for b in buffers:
        if isinstance(b, bytearray):
            for i in range(len(b)):
                b[i] = 0


def backend_banner(backend="auto"):
    return "Back-end: MOCK facade (no real crypto). This is not a liboqs result."


def active_backend_info(backend="auto"):
    return dict(backend="mock", label=backend_banner(backend), headline_result=False)


=======
>>>>>>> origin/main
def capacity(carrier):
    """Stub: returns the plan's capacity figure for a 20 s clip."""
    return MOCK_CAPACITY


<<<<<<< HEAD
def _pass_check(salt, passphrase):
    return hashlib.sha256(salt + passphrase.encode("utf-8")).digest()[:8]


def keygen(level, out_dir, passphrase, backend="auto"):
    header_level(level)
    normalize_backend(backend)
    check_passphrase(passphrase)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    key_id, salt = os.urandom(8), os.urandom(8)
=======
def keygen(level, out_dir):
    if level not in LEVELS:
        raise FacadeError("level must be one of %s" % (LEVELS,))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    key_id = os.urandom(8)
>>>>>>> origin/main
    lv = struct.pack(">H", level)
    ek_path = out_dir / ("ek_%d.bin" % level)
    dk_path = out_dir / ("dk_%d.bin" % level)
    ek_path.write_bytes(b"MOCKEK" + lv + key_id)
<<<<<<< HEAD
    dk_path.write_bytes(b"MOCKDK" + lv + key_id + salt + _pass_check(salt, passphrase))
    return ek_path, dk_path


def _read_ek(path):
    data = Path(path).read_bytes()
    if not data.startswith(b"MOCKEK") or len(data) != 6 + 2 + 8:
        raise KeyMismatchError("not a valid public key file: %s" % path)
    return struct.unpack(">H", data[6:8])[0], data[8:16]


def _read_dk(path, passphrase):
    data = Path(path).read_bytes()
    if not data.startswith(b"MOCKDK") or len(data) != 6 + 2 + 8 + 8 + 8:
        raise KeyMismatchError("not a valid private key file: %s" % path)
    level = struct.unpack(">H", data[6:8])[0]
    key_id, salt, check = data[8:16], data[16:24], data[24:32]
    if _pass_check(salt, passphrase) != check:
        raise WrongPassphraseError("Wrong passphrase.")
    return level, key_id
=======
    dk_path.write_bytes(b"MOCKDK" + lv + key_id)
    return ek_path, dk_path


def _read_key(path, prefix):
    data = Path(path).read_bytes()
    if not data.startswith(prefix) or len(data) != len(prefix) + 2 + 8:
        raise KeyMismatchError("not a valid key file: %s" % path)
    level = struct.unpack(">H", data[len(prefix):len(prefix) + 2])[0]
    return level, data[len(prefix) + 2:]
>>>>>>> origin/main


def _check_mode(mode):
    if mode not in MODES:
        raise FacadeError("mode must be one of %s" % (sorted(MODES),))


def _check_qkd(mode, qkd_key_file):
    if mode == "hybrid-qkdsim":
        if qkd_key_file is None or not Path(qkd_key_file).is_file():
            raise MissingQkdKeyFileError(
                "hybrid-qkdsim needs the simulated-QKD key file (simulation only)")


<<<<<<< HEAD
def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto"):
    _check_mode(mode)
    code = header_level(level)
    normalize_backend(backend)
=======
def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None):
    _check_mode(mode)
    if level not in LEVELS:
        raise FacadeError("level must be one of %s" % (LEVELS,))
>>>>>>> origin/main
    _check_qkd(mode, qkd_key_file)
    carrier, file = Path(carrier), Path(file)
    if not carrier.is_file():
        raise FacadeError("carrier not found: %s" % carrier)
    payload = file.read_bytes()
<<<<<<< HEAD
    ek_level, key_id = _read_ek(ek)
=======
    ek_level, key_id = _read_key(ek, b"MOCKEK")
>>>>>>> origin/main
    if ek_level != level:
        raise KeyMismatchError("key level %d does not match level %d" % (ek_level, level))
    if len(payload) + HEADER_SIZE > capacity(carrier):
        raise PayloadTooLargeError(
            "payload too large: %d B + %d B header > capacity %d B"
            % (len(payload), HEADER_SIZE, capacity(carrier)))
    out = Path(out) if out else carrier.with_name(carrier.stem + "_stego.bin")
<<<<<<< HEAD
    header = struct.pack(HEADER_FMT, MAGIC, VERSION, code, MODES[mode], key_id, len(payload))
=======
    header = struct.pack(HEADER_FMT, MAGIC, VERSION, level, MODES[mode], key_id, len(payload))
>>>>>>> origin/main
    out.write_bytes(header + payload)  # written only after every check passed
    return out


<<<<<<< HEAD
def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto"):
    normalize_backend(backend)
=======
def extract(stego, dk, qkd_key_file=None, out=None):
>>>>>>> origin/main
    stego = Path(stego)
    data = stego.read_bytes()
    if len(data) < HEADER_SIZE:
        raise BadStegoFileError("file too short to be a stego file")
<<<<<<< HEAD
    magic, version, code, mode_byte, key_id, n = struct.unpack(HEADER_FMT, data[:HEADER_SIZE])
    if magic != MAGIC or version != VERSION or mode_byte not in MODE_NAMES or code not in HEADER_TO_LEVEL:
        raise BadStegoFileError("not a valid stego file")
    level, mode = HEADER_TO_LEVEL[code], MODE_NAMES[mode_byte]
    _check_qkd(mode, qkd_key_file)
    dk_level, dk_id = _read_dk(dk, passphrase)
    ss = bytearray(hashlib.sha256(dk_id).digest())  # stands for the 32-byte shared secret
    try:
        if dk_level != level or dk_id != key_id:
            raise KeyMismatchError("wrong key: this dk does not belong to this stego file")
        payload = data[HEADER_SIZE:HEADER_SIZE + n]
        if len(payload) != n:
            raise BadStegoFileError("stego file is truncated")
        out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
        out.write_bytes(payload)
        return out
    finally:
        zeroise_all(ss)
=======
    magic, version, level, mode_byte, key_id, n = struct.unpack(HEADER_FMT, data[:HEADER_SIZE])
    if magic != MAGIC or version != VERSION or mode_byte not in MODE_NAMES:
        raise BadStegoFileError("not a valid stego file")
    mode = MODE_NAMES[mode_byte]
    _check_qkd(mode, qkd_key_file)
    dk_level, dk_id = _read_key(dk, b"MOCKDK")
    if dk_level != level or dk_id != key_id:
        raise KeyMismatchError("wrong key: this dk does not belong to this stego file")
    payload = data[HEADER_SIZE:HEADER_SIZE + n]
    if len(payload) != n:
        raise BadStegoFileError("stego file is truncated")
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    out.write_bytes(payload)
    return out
>>>>>>> origin/main


def _selftest():
    import tempfile
<<<<<<< HEAD
    PW = "correct horse"
=======
>>>>>>> origin/main
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        carrier = td / "carrier.wav"
        carrier.write_bytes(b"RIFFfake")
        msg = td / "msg.txt"
        msg.write_bytes(b"hello facade" * 10)
        qkd = td / "qkd.key"
        qkd.write_bytes(b"simulation")
<<<<<<< HEAD
        ek, dk = keygen(768, td / "keys", PW)
        _, dk2 = keygen(768, td / "keys2", PW)
=======
        ek, dk = keygen(768, td / "keys")
        _, dk2 = keygen(768, td / "keys2")
>>>>>>> origin/main

        for mode in MODES:
            q = qkd if mode == "hybrid-qkdsim" else None
            st = hide(carrier, msg, ek, 768, mode, qkd_key_file=q)
<<<<<<< HEAD
            got = extract(st, dk, PW, qkd_key_file=q)
=======
            got = extract(st, dk, qkd_key_file=q)
>>>>>>> origin/main
            assert got.read_bytes() == msg.read_bytes(), mode

        def fails(exc, fn):
            try:
                fn()
            except exc:
                return True
            return False

        st = hide(carrier, msg, ek, 768, "pqc", out=td / "s.bin")
<<<<<<< HEAD
        assert fails(KeyMismatchError, lambda: extract(st, dk2, PW))
        assert fails(WrongPassphraseError, lambda: extract(st, dk, "wrong passphrase"))
        assert fails(WeakPassphraseError, lambda: keygen(768, td / "k3", "short"))
        assert fails(MissingQkdKeyFileError, lambda: hide(carrier, msg, ek, 768, "hybrid-qkdsim"))
        assert fails(FacadeError, lambda: hide(carrier, msg, ek, 768, "bogus"))
        assert fails(FacadeError, lambda: hide(carrier, msg, ek, 768, "pqc", backend="nope"))
        big = td / "big.bin"
        big.write_bytes(b"x" * (MOCK_CAPACITY + 1))
        target = td / "no_output.bin"
        assert fails(PayloadTooLargeError, lambda: hide(carrier, big, ek, 768, "pqc", out=target))
        assert not target.exists()  # no partial output
        assert [header_level(x) for x in LEVELS] == [1, 2, 3]
        assert normalize_backend("pure") == "pure-python"
        b = bytearray(b"secret")
        zeroise_all(b)
        assert b == bytearray(6)
=======
        assert fails(KeyMismatchError, lambda: extract(st, dk2))
        assert fails(MissingQkdKeyFileError,
                     lambda: hide(carrier, msg, ek, 768, "hybrid-qkdsim"))
        assert fails(FacadeError, lambda: hide(carrier, msg, ek, 768, "bogus"))
        big = td / "big.bin"
        big.write_bytes(b"x" * (MOCK_CAPACITY + 1))
        target = td / "no_output.bin"
        assert fails(PayloadTooLargeError,
                     lambda: hide(carrier, big, ek, 768, "pqc", out=target))
        assert not target.exists()  # no partial output
>>>>>>> origin/main
    print("facade_mock selftest: PASS")


if __name__ == "__main__":
    _selftest()

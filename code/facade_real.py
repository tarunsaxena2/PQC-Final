r"""facade_real.py - the REAL tool-layer facade (interface v2). Replaces facade_mock.

Public names are the same as facade_mock plus the v2 additions (passphrase, backend):

    keygen(level, out_dir, passphrase, backend="auto", hybrid=False)   -> (ek_path, dk_path)
    hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto", gcm=False) -> stego_path
    extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto")                  -> file_path
    capacity(carrier) -> bytes (header + body) ;  max_payload_bytes(carrier, level, mode, gcm) -> bytes
    backend_banner(backend), active_backend_info(backend)

NEW keyword arguments beyond interface v2 (all four members must agree): keygen(hybrid=True) makes the
hybrid-x25519 key pair; hide(gcm=True) selects AES-GCM instead of AES-CBC + HMAC.
Carriers must be 16-bit mono PCM WAV files. Output is written atomically: a failed run leaves no file.
Level conversion 512 / 768 / 1024 to header 1 / 2 / 3 lives ONLY in header_level().
Secrets (shared secret, key block) are wiped best-effort in finally blocks; Python cannot guarantee it.
"""
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import numpy as np  # noqa: E402
from scipy.io import wavfile  # noqa: E402

from audio_layer import audio_core as A  # noqa: E402
from audio_layer.audio_io import WavFormatError, load_wav  # noqa: E402
from container_crypto import body_length, pack_bytes, unpack_bytes  # noqa: E402
from container_header import (MODE_NAMES as HEADER_MODE_NAMES, PREFIX_LEN, ContainerError, Header,  # noqa: E402
                              header_decode, header_encode, peek_header_len)
from key_layer import (FIPS203_SIZES, DkStorageError, KeyLayerError, decapsulate_from_file,  # noqa: E402
                       derive_for_mode, ek_file_info, encapsulate_to_file_key, generate_receiver_keys,
                       select_backend, zeroise_all)
from key_layer import active_backend_info as _active_backend_info  # noqa: E402
from key_layer import backend_banner as _backend_banner  # noqa: E402

MODES = {"pqc": 0, "hybrid-x25519": 1, "hybrid-qkdsim": 2}
LEVELS = (512, 768, 1024)
LEVEL_TO_HEADER = {512: 1, 768: 2, 1024: 3}          # the ONLY place where this conversion lives
HEADER_TO_LEVEL = {v: k for k, v in LEVEL_TO_HEADER.items()}
MIN_PASSPHRASE = 8
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")
X25519_EXTRA = 32
LEN_FIELD = 4


class FacadeError(Exception):
    """Base class for clean, user-readable errors (no secret material in the message)."""


class PayloadTooLargeError(FacadeError):
    pass


class KeyMismatchError(FacadeError):
    pass


class MissingQkdKeyFileError(FacadeError):
    pass


class BadStegoFileError(FacadeError):
    pass


class WeakPassphraseError(FacadeError):
    pass


class WrongPassphraseError(FacadeError):
    pass


class BadCarrierError(FacadeError):
    pass


# ----------------------------------------------------------------------------- helpers
def header_level(level):
    if level not in LEVEL_TO_HEADER:
        raise FacadeError("level must be one of %s" % (LEVELS,))
    return LEVEL_TO_HEADER[level]


def normalize_backend(name):
    n = {"pure": "pure-python", None: "auto"}.get(name, name)
    if n not in BACKENDS:
        raise FacadeError("backend must be one of %s" % (BACKENDS,))
    return n


def check_passphrase(passphrase):
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise WeakPassphraseError("The passphrase must be at least %d characters." % MIN_PASSPHRASE)


def _check_mode(mode):
    if mode not in MODES:
        raise FacadeError("mode must be one of %s" % (sorted(MODES),))


def _check_level(level):
    if level not in LEVELS:
        raise FacadeError("level must be one of %s" % (LEVELS,))


def _check_qkd(mode, qkd_key_file):
    if mode == "hybrid-qkdsim" and (qkd_key_file is None or not Path(qkd_key_file).is_file()):
        raise MissingQkdKeyFileError("hybrid-qkdsim needs the simulated-QKD key file (simulation only)")


def _read_wav(path, exc, what):
    """F-02: every tool WAV read goes through the checked loader (mono 16-bit 44.1 kHz)."""
    path = Path(path)
    if not path.is_file():
        raise exc("%s not found: %s" % (what, path))
    try:
        data, rate = load_wav(path)
    except WavFormatError as err:
        raise exc("%s rejected: %s" % (what, err)) from None
    return rate, data


def _atomic_write(path, writer):
    """writer(tmp_path) writes the data; the target appears only when it is complete."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        writer(tmp)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def _ct_len(level, hybrid):
    return FIPS203_SIZES[level][2] + (X25519_EXTRA if hybrid else 0)


def _header_len(level, hybrid):
    return PREFIX_LEN + _ct_len(level, hybrid) + LEN_FIELD


def _key_error(exc):
    """Map a key-layer error to a facade error."""
    msg = str(exc)
    if isinstance(exc, DkStorageError):
        if "wrong passphrase" in msg:
            return WrongPassphraseError("Wrong passphrase, or the secret key file is damaged.")
        return KeyMismatchError("not a valid key file")
    return KeyMismatchError(msg) if "length" in msg else FacadeError(msg)


# ----------------------------------------------------------------------------- public API
def backend_banner(backend="auto"):
    try:
        return _backend_banner(select_backend(normalize_backend(backend), 768))
    except KeyLayerError as exc:
        raise FacadeError(str(exc)) from None


def active_backend_info(backend="auto"):
    try:
        return _active_backend_info(select_backend(normalize_backend(backend), 768))
    except KeyLayerError as exc:
        raise FacadeError(str(exc)) from None


def capacity(carrier):
    """Total embedding capacity of the carrier in bytes (header + body)."""
    _, clip = _read_wav(carrier, BadCarrierError, "carrier")
    return A.capacity(clip)


def max_payload_bytes(carrier, level, mode, gcm=False):
    """Largest file (bytes) that fits in this carrier for this level / mode / cipher. -1 if none."""
    _check_level(level)
    _check_mode(mode)
    free = capacity(carrier) - _header_len(level, mode == "hybrid-x25519")
    if gcm:
        n = free - 12 - 16
        return -1 if n < 0 else n
    blocks = (free - 16 - 32) // 16
    return -1 if blocks < 1 else (blocks - 1) * 16 + 15


def keygen(level, out_dir, passphrase, backend="auto", hybrid=False):
    _check_level(level)
    if not isinstance(passphrase, str) or len(passphrase) < 12:      # F-05: new keys; old keys still open
        raise WeakPassphraseError("The passphrase must be at least 12 characters.")
    backend = normalize_backend(backend)
    base = "receiver_%d%s" % (level, "_hybrid" if hybrid else "")
    try:
        info = generate_receiver_keys(level, out_dir, passphrase, backend=backend, basename=base, hybrid=hybrid)
    except KeyLayerError as exc:
        raise FacadeError(str(exc)) from None
    return info["ek_path"], info["dk_path"]


def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto", gcm=False):
    _check_mode(mode)
    _check_level(level)
    backend = normalize_backend(backend)
    _check_qkd(mode, qkd_key_file)
    carrier, file = Path(carrier), Path(file)
    if not file.is_file():
        raise FacadeError("file to hide not found: %s" % file)
    out = Path(out) if out else carrier.with_name(carrier.stem + "_stego.wav")
    if out.resolve() == carrier.resolve():
        raise FacadeError("the output file must not replace the carrier")
    rate, clip = _read_wav(carrier, BadCarrierError, "carrier")
    payload = file.read_bytes()
    try:
        ek_level, ek_hybrid = ek_file_info(ek)
    except KeyLayerError:
        raise KeyMismatchError("not a valid key file: %s" % ek) from None
    if ek_level != level:
        raise KeyMismatchError("key level %d does not match level %d" % (ek_level, level))
    if (mode == "hybrid-x25519") != ek_hybrid:
        raise KeyMismatchError("mode %s needs %s key pair" % (mode, "a hybrid-x25519" if mode == "hybrid-x25519" else "a classical (not hybrid)"))
    ss = keys = None
    try:
        try:
            ct, ss, _b, _lv = encapsulate_to_file_key(ek, backend=backend)
            keys = bytearray(derive_for_mode(mode, ss, qkd_key_file))
        except KeyLayerError as exc:
            if "QKD key file" in str(exc):
                raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
            raise FacadeError(str(exc)) from None
        header = Header(level=header_level(level), mode=MODES[mode], kem_ct=ct,
                        body_len=body_length(len(payload), gcm), gcm=bool(gcm))
        try:
            header_bytes = header_encode(header)
        except ContainerError:
            raise FacadeError("the container header rejects this ciphertext (hybrid-x25519 needs the "
                              "header change for a 1120-byte ciphertext)") from None
        try:
            A.check_fits(clip, len(header_bytes), header.body_len)       # before anything is embedded
        except A.PayloadTooLargeError:
            raise PayloadTooLargeError(
                "payload too large: %d B file needs %d B (header %d B + body %d B), carrier holds %d B"
                % (len(payload), len(header_bytes) + header.body_len, len(header_bytes), header.body_len,
                   A.capacity(clip))) from None
        body = pack_bytes(payload, keys, header)
        try:
            stego = A.embed_all(clip, header_bytes, body, bytes(keys[16:32]))
        except A.PayloadTooLargeError as exc:
            raise PayloadTooLargeError(str(exc)) from None
        except A.ClippingError as exc:
            raise BadCarrierError("this carrier is too loud to embed safely: %s" % exc) from None
        _atomic_write(out, lambda p: wavfile.write(str(p), rate, stego))
        return out
    finally:
        zeroise_all(ss, keys)


def _stego_header(clip):
    try:
        total = peek_header_len(A.extract_header(clip, PREFIX_LEN))
        if total > A.capacity(clip):
            raise ContainerError("header longer than the file")
        raw = A.extract_header(clip, total)
        return header_decode(raw), len(raw)
    except (ContainerError, IndexError, ValueError):
        raise BadStegoFileError("not a valid stego file") from None


def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto"):
    check_passphrase(passphrase)
    backend = normalize_backend(backend)
    stego, dk = Path(stego), Path(dk)
    if not dk.is_file():
        raise KeyMismatchError("key file not found: %s" % dk)
    _, clip = _read_wav(stego, BadStegoFileError, "stego file")
    header, hlen = _stego_header(clip)
    mode = HEADER_MODE_NAMES[header.mode]
    _check_qkd(mode, qkd_key_file)
    if header.body_len > A.capacity(clip) - hlen:
        raise BadStegoFileError("stego file header is damaged (body length too large)")
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    ss = keys = None
    try:
        try:
            ss, _b = decapsulate_from_file(dk, header.kem_ct, passphrase, backend=backend)
        except KeyLayerError as exc:
            raise _key_error(exc) from None
        try:
            keys = bytearray(derive_for_mode(mode, ss, qkd_key_file))
        except KeyLayerError:
            raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
        body = A.extract_body(clip, bytes(keys[16:32]), header_len=hlen, body_len=header.body_len)
        try:
            data = unpack_bytes(body, keys, header)               # MAC / tag checked before decrypting
        except ContainerError:
            raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file "
                                   "(authentication failed)") from None
        _atomic_write(out, lambda p: p.write_bytes(data))
        return out
    finally:
        zeroise_all(ss, keys)

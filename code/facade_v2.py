r"""facade_v2.py - tool-layer facade, Week 5 (v8). Adds three things to facade_real WITHOUT changing it:

    sign_keygen(out_dir, passphrase)                         -> (vk_path, sk_path)
    hide(..., ct_file=PATH, sign_key=SK, sign_passphrase=P)  -> HideResult(stego, ct_file, sig_file)
    extract(..., ct_file=PATH, verify_key=VK, sig_file=PATH) -> ExtractResult(out, signature)

--ct-file   the KEM ciphertext is written to a separate file and is NOT carried in the audio. Until Uday's container
            v2 exists the header keeps a random placeholder of the same length, so the audio capacity does not change.
            The real header (with the real ciphertext) is what the MAC / tag and the signature cover.
--sign      the sender signs (ML-DSA-65) the embedded bytes: real header + body. Until container v2 has a signature
            field the signature is a side file (<stego>.sig). Swap in the container field when it lands.
--verify    extract checks that signature BEFORE decrypting and writes no output if it is wrong.

Exit codes (EXIT_CODES): 0 ok, 1 cancelled, 2 other error, 3 bad signature, 4 wrong key / passphrase / authentication,
5 missing or bad side file (--ct-file, signature, QKD key), 6 bad stego file / carrier / unsupported audio, 7 payload too big.
Same public names for hide / extract / keygen / capacity as facade_real. No secret goes into an error message.
"""
import hashlib
import os
import sys
from dataclasses import dataclass, replace
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import facade_real as F  # noqa: E402
import sign_keys_v2 as SK  # noqa: E402
from audio_layer import audio_core as A  # noqa: E402
from container_crypto import body_length, pack_bytes, unpack_bytes  # noqa: E402
from container_header import MODE_NAMES as HEADER_MODE_NAMES  # noqa: E402
from container_header import ContainerError, Header, header_encode  # noqa: E402
from key_layer import KeyLayerError, decapsulate_from_file, derive_for_mode, ek_file_info  # noqa: E402
from key_layer import encapsulate_to_file_key, zeroise_all  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402
from scipy.io import wavfile  # noqa: E402

FacadeError = F.FacadeError
keygen, capacity, max_payload_bytes = F.keygen, F.capacity, F.max_payload_bytes
backend_banner, active_backend_info = F.backend_banner, F.active_backend_info
PayloadTooLargeError, KeyMismatchError = F.PayloadTooLargeError, F.KeyMismatchError
MissingQkdKeyFileError, BadStegoFileError = F.MissingQkdKeyFileError, F.BadStegoFileError
WrongPassphraseError, BadCarrierError, WeakPassphraseError = F.WrongPassphraseError, F.BadCarrierError, F.WeakPassphraseError

SIG_DOMAIN = b"PQC-STEGO embedded-bytes signature v2"
CT_MAGIC, SIG_MAGIC = b"PQCT", b"PQSG"


class BadSignatureError(FacadeError):
    pass


class MissingSignatureError(FacadeError):
    pass


class MissingCtFileError(FacadeError):
    pass


class BadCtFileError(FacadeError):
    pass


class SigningUnavailableError(FacadeError):
    pass


class SigningKeyError(FacadeError):
    pass


EXIT_CODES = [(BadSignatureError, 3), (MissingSignatureError, 5), (MissingCtFileError, 5), (BadCtFileError, 5),
              (MissingQkdKeyFileError, 5), (WrongPassphraseError, 4), (KeyMismatchError, 4), (SigningKeyError, 4),
              (PayloadTooLargeError, 7), (BadStegoFileError, 6), (BadCarrierError, 6), (FacadeError, 2)]


def exit_code_for(exc):
    for cls, code in EXIT_CODES:
        if isinstance(exc, cls):
            return code
    return 2


@dataclass(frozen=True)
class HideResult:
    stego: Path
    ct_file: object = None
    sig_file: object = None


@dataclass(frozen=True)
class ExtractResult:
    out: Path
    signature: str          # "valid" or "not checked"


# ----------------------------------------------------------------------------- side files
def _signed_message(header_bytes, body):
    return SIG_DOMAIN + hashlib.sha256(bytes(header_bytes) + bytes(body)).digest()


def _need_sign():
    if not SIGN.available():
        raise SigningUnavailableError("signing needs liboqs with ML-DSA-65, which is not available here")


def sign_keygen(out_dir, passphrase, name="sender_sign"):
    _need_sign()
    if not isinstance(passphrase, str) or len(passphrase) < 12:     # same error and exit code (2) as keygen
        raise F.WeakPassphraseError("The passphrase must be at least 12 characters.")
    try:
        return SK.generate(out_dir, passphrase, name)
    except SK.SignKeyError as exc:
        raise SigningKeyError(str(exc)) from None


def write_ct_file(path, level, mode, ct):
    Path(path).write_bytes(CT_MAGIC + bytes([level, mode]) + bytes(ct))


def read_ct_file(path, header):
    path = Path(path)
    if not path.is_file():
        raise MissingCtFileError("--ct-file not found: %s" % path)
    data = path.read_bytes()
    n = len(header.kem_ct)
    if data[:4] != CT_MAGIC or len(data) != 6 + n or data[4] != header.level or data[5] != header.mode:
        raise BadCtFileError("the ciphertext file does not match this stego file (wrong file, level or mode)")
    return data[6:]


def write_sig_file(path, signature):
    Path(path).write_bytes(SIG_MAGIC + bytes([1]) + bytes(signature))


def read_sig_file(path):
    path = Path(path)
    if not path.is_file():
        raise MissingSignatureError("signature file not found: %s" % path)
    data = path.read_bytes()
    if data[:4] != SIG_MAGIC or data[4] != 1 or len(data) < 6:
        raise BadSignatureError("not a valid signature file")
    return data[5:]


def default_sig_path(stego):
    return Path(str(stego) + ".sig")


# ----------------------------------------------------------------------------- hide
def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto", gcm=False,
         ct_file=None, sign_key=None, sign_passphrase=None, sig_out=None):
    F._check_mode(mode)
    F._check_level(level)
    backend = F.normalize_backend(backend)
    F._check_qkd(mode, qkd_key_file)
    carrier, file = Path(carrier), Path(file)
    if not file.is_file():
        raise FacadeError("file to hide not found: %s" % file)
    out = Path(out) if out else carrier.with_name(carrier.stem + "_stego.wav")
    if out.resolve() == carrier.resolve():
        raise FacadeError("the output file must not replace the carrier")
    sign_sk = None
    if sign_key is not None:                      # fail first: a wrong passphrase must leave nothing behind
        _need_sign()
        try:
            sign_sk, alg = SK.read_sk(sign_key, sign_passphrase or "")
        except FileNotFoundError:
            raise SigningKeyError("signing-key file not found: %s" % sign_key) from None
        except SK.SignKeyError as exc:
            raise SigningKeyError(str(exc)) from None
        if alg != SIGN.DEFAULT_ALG:
            raise SigningKeyError("unsupported signature algorithm: %s" % alg)
    rate, clip = F._read_wav(carrier, BadCarrierError, "carrier")
    payload = file.read_bytes()
    try:
        ek_level, ek_hybrid = ek_file_info(ek)
    except KeyLayerError:
        raise KeyMismatchError("not a valid key file: %s" % ek) from None
    if ek_level != level:
        raise KeyMismatchError("key level %d does not match level %d" % (ek_level, level))
    if (mode == "hybrid-x25519") != ek_hybrid:
        raise KeyMismatchError("mode %s needs %s key pair" % (
            mode, "a hybrid-x25519" if mode == "hybrid-x25519" else "a classical (not hybrid)"))
    ss = keys = None
    written = []
    try:
        try:
            ct, ss, _b, _lv = encapsulate_to_file_key(ek, backend=backend)
            keys = bytearray(derive_for_mode(mode, ss, qkd_key_file))
        except KeyLayerError as exc:
            if "QKD key file" in str(exc):
                raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
            raise FacadeError(str(exc)) from None
        header = Header(level=F.header_level(level), mode=F.MODES[mode], kem_ct=ct,
                        body_len=body_length(len(payload), gcm), gcm=bool(gcm))
        try:
            real_header = header_encode(header)
        except ContainerError:
            raise FacadeError("the container header rejects this ciphertext") from None
        embedded = header_encode(replace(header, kem_ct=os.urandom(len(ct)))) if ct_file else real_header
        try:
            A.check_fits(clip, len(embedded), header.body_len)
        except A.PayloadTooLargeError:
            raise PayloadTooLargeError(
                "payload too large: %d B file needs %d B (header %d B + body %d B), carrier holds %d B"
                % (len(payload), len(embedded) + header.body_len, len(embedded), header.body_len,
                   A.capacity(clip))) from None
        body = pack_bytes(payload, keys, header)            # the MAC / tag covers the REAL header
        signature = None
        if sign_sk is not None:
            with SIGN._oqs().Signature(SIGN.DEFAULT_ALG, sign_sk) as s:
                signature = bytes(s.sign(_signed_message(real_header, body)))
        try:
            stego = A.embed_all(clip, embedded, body, bytes(keys[16:32]))
        except A.PayloadTooLargeError as exc:
            raise PayloadTooLargeError(str(exc)) from None
        except A.ClippingError as exc:
            raise BadCarrierError("this carrier is too loud to embed safely: %s" % exc) from None
        ct_path = sig_path = None
        try:
            F._atomic_write(out, lambda p: wavfile.write(str(p), rate, stego))
            written.append(out)
            if ct_file:
                ct_path = Path(ct_file)
                F._atomic_write(ct_path, lambda p: write_ct_file(p, header.level, header.mode, ct))
                written.append(ct_path)
            if signature is not None:
                sig_path = Path(sig_out) if sig_out else default_sig_path(out)
                F._atomic_write(sig_path, lambda p: write_sig_file(p, signature))
                written.append(sig_path)
        except Exception:
            for p in written:                                  # a failed run leaves no half set of files
                p.unlink(missing_ok=True)
            raise
        return HideResult(out, ct_path, sig_path)
    finally:
        zeroise_all(ss, keys, sign_sk)


# ----------------------------------------------------------------------------- extract
def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto",
            ct_file=None, verify_key=None, sig_file=None):
    F.check_passphrase(passphrase)
    backend = F.normalize_backend(backend)
    stego, dk = Path(stego), Path(dk)
    if not dk.is_file():
        raise KeyMismatchError("key file not found: %s" % dk)
    vk = None
    if verify_key is not None:                    # read the sender's key and signature first: cheap, and fail early
        _need_sign()
        try:
            vk, alg = SK.read_vk(verify_key)
        except FileNotFoundError:
            raise SigningKeyError("verification-key file not found: %s" % verify_key) from None
        except SK.SignKeyError as exc:
            raise SigningKeyError(str(exc)) from None
        if alg != SIGN.DEFAULT_ALG:
            raise SigningKeyError("unsupported signature algorithm: %s" % alg)
        signature = read_sig_file(sig_file or default_sig_path(stego))
    _, clip = F._read_wav(stego, BadStegoFileError, "stego file")
    header, hlen = F._stego_header(clip)
    mode = HEADER_MODE_NAMES[header.mode]
    F._check_qkd(mode, qkd_key_file)
    if header.body_len > A.capacity(clip) - hlen:
        raise BadStegoFileError("stego file header is damaged (body length too large)")
    if ct_file is not None:
        header = replace(header, kem_ct=read_ct_file(ct_file, header))
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    ss = keys = None
    try:
        try:
            ss, _b = decapsulate_from_file(dk, header.kem_ct, passphrase, backend=backend)
        except KeyLayerError as exc:
            raise F._key_error(exc) from None
        try:
            keys = bytearray(derive_for_mode(mode, ss, qkd_key_file))
        except KeyLayerError:
            raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
        body = A.extract_body(clip, bytes(keys[16:32]), header_len=hlen, body_len=header.body_len)
        if vk is not None:                                    # before decrypting, and before any output exists
            try:
                with SIGN._oqs().Signature(SIGN.DEFAULT_ALG) as s:
                    good = bool(s.verify(_signed_message(header_encode(header), body), bytes(signature), bytes(vk)))
            except Exception:
                good = False
            if not good:
                raise BadSignatureError("the sender signature is NOT valid for this stego file "
                                        "(wrong sender key, changed file, or missing --ct-file)")
        try:
            data = unpack_bytes(body, keys, header)
        except ContainerError:
            hint = "" if ct_file else " If the file was hidden with --ct-file, pass the same --ct-file."
            raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file "
                                   "(authentication failed)." + hint) from None
        F._atomic_write(out, lambda p: p.write_bytes(data))
        return ExtractResult(out, "valid" if vk is not None else "not checked")
    finally:
        zeroise_all(ss, keys)

r"""facade_cv2.py - facade on Uday's container v2 (code/container_v2.py): AES-256-GCM, no magic, signature INSIDE the container.

Same public functions as facade_v2 (hide / extract / keygen / sign_keygen / capacity / max_payload_bytes), so tool_cli_v2.py
selects it with  --container v2.  Differences for the user:
  * hide    --sign SENDER.sk          signature is a field inside the sealed block (no .sig file; --sig-out is not used)
  * extract --ek RECEIVER.ek          REQUIRED: the key blob is masked with a value derived from the receiver public key
  * extract --verify SENDER.vk        container finalize(require_signature=True): unsigned or wrongly signed -> exit 3
  * the mode is inside the encrypted block: extract tries pqc / hybrid-x25519 (hybrid .ek) / hybrid-qkdsim (if a QKD file is given)
  * --ct-file                          real ciphertext is NOT in the audio; the blob keeps random bytes in its place

STAND-INS until teammates deliver (each is ONE small class/function below, swap it and nothing else changes):
  KeyAdapter   Vaibhav: 32-byte k_aes and 16-byte k_perm per mode + verify(message, sig). Now: k_aes = SHA-256 of the 64-byte
               key block (TEMPORARY derivation, not reviewed), k_perm = bytes 16..32 of the block, verify = ML-DSA-65 with the given .vk.
  AudioAdapter Yatharth: key blob placed by header_seed(ek), sealed block by K_perm. Now: blob at the FIXED first positions
               (embed_all header), sealed block permuted by K_perm. So the blob position is still a fixed pattern (not seeded yet).
"""
import os
import sys
from dataclasses import replace
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import hashlib
import container_v2 as C2  # noqa: E402
import facade_real as F  # noqa: E402
import facade_v2 as R  # noqa: E402

import sign_keys_v2 as SK  # noqa: E402
from audio_layer import audio_core as A  # noqa: E402
from container_header import LEVEL_OF, ContainerError  # noqa: E402
from key_layer import KeyLayerError, decapsulate_from_file, derive_for_mode, ek_file_info  # noqa: E402
from key_layer import encapsulate_to_file_key, zeroise_all  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402
from key_layer.dk_storage import read_ek  # noqa: E402
from scipy.io import wavfile  # noqa: E402

FacadeError = F.FacadeError
keygen, capacity, backend_banner, active_backend_info = R.keygen, F.capacity, F.backend_banner, F.active_backend_info
sign_keygen = R.sign_keygen
HideResult, ExtractResult = R.HideResult, R.ExtractResult
PayloadTooLargeError, KeyMismatchError = F.PayloadTooLargeError, F.KeyMismatchError
MissingQkdKeyFileError, BadStegoFileError, BadCarrierError = F.MissingQkdKeyFileError, F.BadStegoFileError, F.BadCarrierError
BadSignatureError, BadCtFileError, MissingCtFileError = R.BadSignatureError, R.BadCtFileError, R.MissingCtFileError
SigningKeyError, MissingSignatureError = R.SigningKeyError, R.MissingSignatureError
exit_code_for = R.exit_code_for
MODE_BY_NAME = {"pqc": C2.MODE_PQC, "hybrid-x25519": C2.MODE_HYBRID_X25519, "hybrid-qkdsim": C2.MODE_HYBRID_QKDSIM}
NAME_BY_MODE = {v: k for k, v in MODE_BY_NAME.items()}
SPLIT = 1088            # ML-KEM-768 ct; in hybrid-x25519 the key layer's ct is 1088 + 32 (the X25519 public key = slot32)


class KeyAdapter:
    """STAND-IN for the key layer (Vaibhav). Replace this class with his 32-byte k_aes / 16-byte k_perm derivation."""

    @staticmethod
    def material(mode, ss, qkd_key_file):
        keys = bytearray(derive_for_mode(mode, ss, qkd_key_file))
        k_aes = hashlib.sha256(b"PQCS2-kaes-TEMPORARY" + bytes(keys)).digest()
        k_perm = bytes(keys[16:32])
        zeroise_all(keys)
        return k_aes, k_perm

    @staticmethod
    def signer(sk_bytes):
        def sign(message):
            with SIGN._oqs().Signature(SIGN.DEFAULT_ALG, sk_bytes) as s:
                return bytes(s.sign(bytes(message)))
        return sign

    @staticmethod
    def verifier(vk_bytes):
        def verify(message, signature):
            with SIGN._oqs().Signature(SIGN.DEFAULT_ALG) as s:
                return bool(s.verify(bytes(message), bytes(signature), bytes(vk_bytes)))
        return verify


class AudioAdapter:
    """STAND-IN for the audio layer (Yatharth): header_seed(ek) placement is not there yet (blob at fixed positions)."""

    @staticmethod
    def embed(clip, blob_wire, sealed, k_perm, ek):
        return A.embed_all(clip, blob_wire, sealed, k_perm)

    @staticmethod
    def check_fits(clip, blob_len, sealed_len):
        A.check_fits(clip, blob_len, sealed_len)

    @staticmethod
    def read_blob(clip, n, ek):
        return A.extract_header(clip, n)

    @staticmethod
    def read_sealed(clip, blob_len, ek):
        return lambda k_perm, n: A.extract_body(clip, k_perm, header_len=blob_len, body_len=n)


def _need_sign():
    R._need_sign()


def max_payload_bytes(carrier, level, mode, gcm=False, signed=False):
    """Largest payload: capacity - key blob - nonce - plaintext header - tag (- signature when signed)."""
    cap = F.capacity(carrier)
    sig = 3309 if signed else 0
    return max(0, cap - C2.blob_len(LEVEL_OF[level]) - C2.sealed_len_for(sig, 0))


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
    signer = None
    if sign_key is not None:                      # fail before anything else: nothing may be left behind
        _need_sign()
        try:
            sk, alg = SK.read_sk(sign_key, sign_passphrase or "")
        except FileNotFoundError:
            raise SigningKeyError("signing-key file not found: %s" % sign_key) from None
        except SK.SignKeyError as exc:
            raise SigningKeyError(str(exc)) from None
        if alg != SIGN.DEFAULT_ALG:
            raise SigningKeyError("unsupported signature algorithm: %s" % alg)
        signer = KeyAdapter.signer(sk)
    rate, clip = F._read_wav(carrier, BadCarrierError, "carrier")
    payload = file.read_bytes()
    try:
        ek_level, ek_hybrid = ek_file_info(ek)
        _, ek_bytes = read_ek(ek)
    except KeyLayerError:
        raise KeyMismatchError("not a valid key file: %s" % ek) from None
    if ek_level != level:
        raise KeyMismatchError("key level %d does not match level %d" % (ek_level, level))
    if (mode == "hybrid-x25519") != ek_hybrid:
        raise KeyMismatchError("mode %s needs %s key pair" % (
            mode, "a hybrid-x25519" if mode == "hybrid-x25519" else "a classical (not hybrid)"))
    clevel = LEVEL_OF[level]
    ss = None
    written = []
    try:
        try:
            ct_full, ss, _b, _lv = encapsulate_to_file_key(ek, backend=backend)
            k_aes, k_perm = KeyAdapter.material(mode, ss, qkd_key_file)
        except KeyLayerError as exc:
            if "QKD key file" in str(exc):
                raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
            raise FacadeError(str(exc)) from None
        kem_ct, slot = bytes(ct_full[:C2.CT_LEN[clevel]]), (bytes(ct_full[C2.CT_LEN[clevel]:]) or None)
        try:
            sig_len = 3309 if signer else 0
            AudioAdapter.check_fits(clip, C2.blob_len(clevel), C2.sealed_len_for(sig_len, len(payload)))
        except A.PayloadTooLargeError:
            raise PayloadTooLargeError(
                "payload too large: %d B file needs %d B (key blob %d B + sealed block %d B), carrier holds %d B"
                % (len(payload), C2.blob_len(clevel) + C2.sealed_len_for(sig_len, len(payload)), C2.blob_len(clevel),
                   C2.sealed_len_for(sig_len, len(payload)), A.capacity(clip))) from None
        try:
            wire, sealed = C2.pack_v2(payload, k_aes, clevel, MODE_BY_NAME[mode], kem_ct, ek_bytes, slot32=slot,
                                      signer=signer)
        except ContainerError as exc:
            raise FacadeError(str(exc)) from None
        if ct_file:                                # the ciphertext leaves the audio: random bytes take its place
            wire = os.urandom(C2.CT_LEN[clevel]) + wire[C2.CT_LEN[clevel]:]
        try:
            stego = AudioAdapter.embed(clip, wire, sealed, k_perm, ek_bytes)
        except A.PayloadTooLargeError as exc:
            raise PayloadTooLargeError(str(exc)) from None
        except A.ClippingError as exc:
            raise BadCarrierError("this carrier is too loud to embed safely: %s" % exc) from None
        ct_path = None
        try:
            F._atomic_write(out, lambda p: wavfile.write(str(p), rate, stego))
            written.append(out)
            if ct_file:
                ct_path = Path(ct_file)
                F._atomic_write(ct_path, lambda p: R.write_ct_file(p, clevel, MODE_BY_NAME[mode], kem_ct))
                written.append(ct_path)
        except Exception:
            for p in written:
                p.unlink(missing_ok=True)
            raise
        return HideResult(out, ct_path, None)
    finally:
        zeroise_all(ss)


def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto",
            ct_file=None, verify_key=None, sig_file=None, ek=None):
    F.check_passphrase(passphrase)
    backend = F.normalize_backend(backend)
    stego, dk = Path(stego), Path(dk)
    if not dk.is_file():
        raise KeyMismatchError("key file not found: %s" % dk)
    if ek is None or not Path(ek).is_file():
        raise MissingCtFileError("container v2 needs the receiver public key: pass --ek RECEIVER.ek")
    try:
        level, hybrid = ek_file_info(ek)
        _, ek_bytes = read_ek(ek)
    except KeyLayerError:
        raise KeyMismatchError("not a valid key file: %s" % ek) from None
    clevel = LEVEL_OF[level]
    verify = None
    if verify_key is not None:
        _need_sign()
        try:
            vk, alg = SK.read_vk(verify_key)
        except FileNotFoundError:
            raise SigningKeyError("verification-key file not found: %s" % verify_key) from None
        except SK.SignKeyError as exc:
            raise SigningKeyError(str(exc)) from None
        if alg != SIGN.DEFAULT_ALG:
            raise SigningKeyError("unsupported signature algorithm: %s" % alg)
        verify = KeyAdapter.verifier(vk)
    _, clip = F._read_wav(stego, BadStegoFileError, "stego file")
    n = C2.blob_len(clevel)
    if n > A.capacity(clip):
        raise BadStegoFileError("not a valid stego file")
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    try:
        blob = C2.read_blob(AudioAdapter.read_blob(clip, n, ek_bytes), ek_bytes, clevel, A.capacity(clip) - n)
    except ContainerError:
        raise BadStegoFileError("not a valid stego file, or not made for this receiver key") from None
    ct_real = None
    if ct_file is not None:
        path = Path(ct_file)
        if not path.is_file():
            raise MissingCtFileError("--ct-file not found: %s" % path)
        data = path.read_bytes()
        if data[:4] != R.CT_MAGIC or data[4] != clevel or len(data) != 6 + len(blob.kem_ct):
            raise BadCtFileError("the ciphertext file does not match this stego file (wrong file, level or mode)")
        ct_real = data[6:]
        blob = replace(blob, kem_ct=ct_real, plain=ct_real + blob.plain[len(ct_real):])
    modes = ["hybrid-x25519"] if hybrid else ["pqc"] + (["hybrid-qkdsim"] if qkd_key_file else [])
    ss = None
    try:
        ct_full = blob.kem_ct + (blob.slot32 if hybrid else b"")
        try:
            ss, _b = decapsulate_from_file(dk, ct_full, passphrase, backend=backend)
        except KeyLayerError as exc:
            raise F._key_error(exc) from None
        cands = []
        for m in modes:
            try:
                k_aes, k_perm = KeyAdapter.material(m, ss, qkd_key_file)
            except KeyLayerError:
                raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
            cands.append((MODE_BY_NAME[m], k_aes, k_perm))
        try:
            opened = C2.open_with_candidates(blob, cands, AudioAdapter.read_sealed(clip, n, ek_bytes))
        except ContainerError:
            hint = "" if ct_file else " If the file was hidden with --ct-file, pass the same --ct-file."
            if qkd_key_file is None and not hybrid:
                hint += " If it used hybrid-qkdsim, pass --qkd-key-file."
            raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file "
                                   "(authentication failed)." + hint) from None
        try:
            result = C2.finalize(opened, blob, ek_bytes, verify=verify, require_signature=verify is not None)
        except C2.SignatureError:
            raise BadSignatureError("the sender signature is NOT valid for this stego file "
                                    "(wrong sender key, unsigned file, or changed file)") from None
        F._atomic_write(out, lambda p: p.write_bytes(result.payload))
        return ExtractResult(out, "valid" if result.verified else "not checked")
    finally:
        zeroise_all(ss)

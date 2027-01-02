r"""facade_cv2.py - facade on Uday's container v2 (code/container_v2.py) and Vaibhav's key layer v2 (key_layer/session_v2.py,
sender_auth.py): AES-256-GCM, no magic, signature INSIDE the container, sender key PINNED by the receiver.

Same public names as facade_v2 for keygen / hide / extract / capacity, so tool_cli_v2.py selects it with  --container v2.
  * sign-keygen --out DIR --name alice   -> alice.sigvk (public) + alice.sigsk.enc (encrypted) and a fingerprint to compare
  * pin-add --store pins.json --name alice --vk alice.sigvk --fingerprint xxxx-...   (receiver pins the sender, fingerprint from a trusted channel)
  * hide    --sign alice.sigsk.enc        signature is a field inside the sealed block (no .sig file)
  * extract --ek RECEIVER.ek              REQUIRED: the key blob is masked with a value derived from the receiver public key
  * extract --verify --pin-store pins.json --sender alice   the PINNED key is used, never a key that comes with the file
  * the mode is inside the encrypted block: the key layer returns candidate modes and the container tries them
  * --ct-file                              real ciphertext is NOT in the audio; the blob keeps random bytes in its place

Audio placement: AudioAdapter uses audio_v2 (V2.header_seed(ek) places the blob at keyed positions; public-key derived, so obfuscation only, not secrecy).
"""
import os
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import container_v2 as C2  # noqa: E402
import container_v2_glue as G  # noqa: E402
import container_v3 as C3  # noqa: E402
import container_v3_glue as G3  # noqa: E402
import facade_real as F  # noqa: E402
import facade_v2 as R  # noqa: E402

from audio_layer import audio_v3 as V3
from key_layer.stego_key import position_seed, read_stego_key
from audio_layer import audio_core as A  # noqa: E402
from audio_layer import audio_v2 as V2  # noqa: E402
from audio_layer import ecc_rs as RS  # noqa: E402
from container_header import LEVEL_OF, ContainerError  # noqa: E402
from key_layer import KeyLayerError, QkdKeyFileError, ek_file_info  # noqa: E402
from key_layer import PinnedVerifier, PinStore, SenderAuthError, Signer  # noqa: E402
from key_layer.sender_auth import available as sig_available, generate_sender_keys, signature_size  # noqa: E402
from key_layer.dk_storage import read_ek  # noqa: E402
from key_layer.receiver_auth import ReceiverAuthError, sign_receiver_key, verify_receiver_key  # noqa: E402
from scipy.io import wavfile  # noqa: E402

FacadeError = F.FacadeError
keygen, capacity, backend_banner, active_backend_info = R.keygen, F.capacity, F.backend_banner, F.active_backend_info
HideResult, ExtractResult = R.HideResult, R.ExtractResult
PayloadTooLargeError, KeyMismatchError = F.PayloadTooLargeError, F.KeyMismatchError
MissingQkdKeyFileError, BadStegoFileError, BadCarrierError = F.MissingQkdKeyFileError, F.BadStegoFileError, F.BadCarrierError
BadSignatureError, BadCtFileError, MissingCtFileError = R.BadSignatureError, R.BadCtFileError, R.MissingCtFileError
SigningKeyError, MissingSignatureError = R.SigningKeyError, R.MissingSignatureError
exit_code_for = R.exit_code_for
MODE_BY_NAME = {"pqc": C2.MODE_PQC, "hybrid-x25519": C2.MODE_HYBRID_X25519, "hybrid-qkdsim": C2.MODE_HYBRID_QKDSIM}
NAME_BY_MODE = {v: k for k, v in MODE_BY_NAME.items()}
SPLIT = 1088            # ML-KEM-768 ct; in hybrid-x25519 the key layer's ct is 1088 + 32 (the X25519 public key = slot32)


class AudioAdapter:
    """Audio layer v2 (audio_layer.audio_v2): header at keyed positions from header_seed(ek), low-payload policy.

    ecc=True (V8-6): header and body are stored with Reed-Solomon parity (RS(255,223)), so a few wrong bytes per block
    after noise are corrected. The stored lengths are then coded_len(n); the reader must use the same setting."""

    @staticmethod
    def stored(n, ecc):
        return RS.coded_len(n) if ecc else n

    @staticmethod
    def embed(clip, blob_wire, sealed, k_perm, ek, ecc=False, stego_key=None):
        if stego_key is not None:                    # v3 adds its own Reed-Solomon
            return V3.embed_all_v3(clip, blob_wire, sealed, k_perm, position_seed(stego_key, ek))
        if ecc:
            blob_wire, sealed = RS.encode(blob_wire), RS.encode(sealed)
        return V2.embed_all_v2(clip, blob_wire, sealed, k_perm, V2.header_seed(ek))

    @staticmethod
    def check_fits(clip, blob_len, sealed_len, ecc=False, stego_key=None):
        if stego_key is not None:
            hl, bl = V3.coded_len(blob_len), V3.coded_len(sealed_len)
            V3.check_policy(clip, hl + bl)
            A.check_fits(clip[2 * A.FRAME:], hl, bl)   # guard frame and sync frame carry no data
            return
        bl, sl = AudioAdapter.stored(blob_len, ecc), AudioAdapter.stored(sealed_len, ecc)
        A.check_fits(clip, bl, sl)
        V2.check_policy(clip, bl, sl)

    @staticmethod
    def read_blob(clip, n, ek, ecc=False, stego_key=None):
        if stego_key is not None:
            return V3.extract_header_v3(clip, position_seed(stego_key, ek), n)
        raw = V2.extract_header_v2(clip, AudioAdapter.stored(n, ecc), V2.header_seed(ek))
        if not ecc:
            return raw
        try:
            return RS.decode(raw, n)
        except RS.RsError:
            raise ContainerError("header damaged beyond repair") from None

    @staticmethod
    def read_sealed(clip, blob_len, ek, ecc=False, stego_key=None):
        if stego_key is not None:
            def read_v3(k_perm, n):
                try:
                    return V3.extract_body_v3(clip, k_perm, position_seed(stego_key, ek), blob_len, n)
                except V3.EccError:                    # wrong key candidate or too much damage: authentication fails
                    return bytes(n)
            return read_v3
        seed = V2.header_seed(ek)
        hl = AudioAdapter.stored(blob_len, ecc)
        if not ecc:
            return lambda k_perm, n: V2.extract_body_v2(clip, k_perm, seed, hl, n)

        def read(k_perm, n):
            raw = V2.extract_body_v2(clip, k_perm, seed, hl, RS.coded_len(n))
            try:
                return RS.decode(raw, n)
            except RS.RsError:                     # wrong key candidate or too much damage: authentication will fail
                return bytes(n)
        return read


class ReplayRejectedError(BadSignatureError):
    """F-08: a genuine message that must not be accepted (seen before, too old, from the future) - exit code 3."""


def default_replay_store(dk):
    """One seen-message store per receiver secret key, next to the key."""
    return Path(dk).with_name(Path(dk).name + ".seen.db")


def _container(stego_key):
    """With a stego key the tool writes container v3 (timestamp + message id); without one, the older v2."""
    return C2 if stego_key is None else C3


def _deliver(out, result, guard):
    """F-08 order: temp file in the same folder, record the id, rename. A failed rename gives the id back."""
    fd, name = tempfile.mkstemp(prefix=out.name + ".", suffix=".tmp", dir=str(out.parent))
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(result.payload)
        if guard is not None:
            guard.commit(result.msg_id, result.timestamp)       # ReplayError if another run got there first
        try:
            os.replace(tmp, out)
        except OSError as exc:
            if guard is None:
                raise
            guard.forget(result.msg_id)                          # not delivered: do not use up the id
            raise FacadeError("could not write the output file (%s); the message was not used up, try again"
                              % exc.strerror) from None
    finally:
        tmp.unlink(missing_ok=True)


def load_stego_key(path):
    """The secret 32-byte stego key file (one per sender-receiver pair)."""
    try:
        return read_stego_key(path)
    except (KeyLayerError, OSError) as exc:
        raise KeyMismatchError("stego key rejected: %s" % exc) from None


_AUDIO_ERRORS = {   # exception class name (audio layer, Yatharth V8-4 / V8-6) -> (facade error, message)
    "AudioFormatError": (BadCarrierError, "the audio must be a mono 16-bit PCM WAV file (float, stereo, 8/24-bit, wrong sample rate "
                                          "or a damaged file are not accepted)"),
    "PolicyError": (PayloadTooLargeError, "the payload is above the low-payload limit of this audio layer"),
    "LowPayloadPolicyError": (PayloadTooLargeError, "the payload is above the low-payload limit of this audio layer"),
    "StegoKeyError": (KeyMismatchError, "the stego key is not usable"),
    "CapacityError": (PayloadTooLargeError, "the payload does not fit into this carrier"),
    "CoverReuseError": (FacadeError, "this cover audio was already used for a stego file; use a different cover "
                                     "(or allow reuse, if the tool offers it)"),
    "SyncError": (BadStegoFileError, "the hidden data was not found: wrong key, the audio was cut at the end or changed too much"),
    "EccError": (BadStegoFileError, "the hidden data is damaged beyond repair (too many wrong bytes after noise or processing)"),
    "HeaderError": (KeyMismatchError, "wrong key, or no hidden data in this audio"),
}


def map_audio_error(exc):
    """-> a facade error with a clean message for an audio-layer exception, or None when it is not one of them."""
    hit = _AUDIO_ERRORS.get(type(exc).__name__)
    if hit is None:
        return None
    cls, msg = hit
    detail = str(exc).strip()
    return cls(msg + (" (%s)" % detail if detail else ""))


def _need_sign():
    if not sig_available():
        raise R.SigningUnavailableError("signing needs liboqs with ML-DSA-65, which is not available here")


def sign_keygen_info(out_dir, passphrase, name="sender"):
    """-> {'vk_path','sk_path','fingerprint','alg'}. The receiver compares the fingerprint over a trusted channel."""
    _need_sign()
    if not isinstance(passphrase, str) or len(passphrase) < 12:     # same error and exit code (2) as keygen
        raise R.WeakPassphraseError("The passphrase must be at least 12 characters.")
    try:
        return generate_sender_keys(out_dir, passphrase, basename=name)
    except SenderAuthError as exc:
        raise SigningKeyError(str(exc)) from None


def sign_keygen(out_dir, passphrase, name="sender"):
    info = sign_keygen_info(out_dir, passphrase, name)
    return info["vk_path"], info["sk_path"]


def sign_ek(ek, sign_key, passphrase, out=None, overwrite=False):
    """Receiver: sign the public key file with the identity signing key. -> signature path."""
    _need_sign()
    try:
        with Signer.from_file(sign_key, passphrase or "") as s:
            return sign_receiver_key(ek, s, out, overwrite)
    except KeyLayerError as exc:
        raise SigningKeyError(str(exc)) from None


def pin_add(store, name, vk, fingerprint, replace=False):
    """Receiver: pin the sender key. Nothing is stored unless the fingerprint matches the key file."""
    try:
        return PinStore(store).add(name, vk, fingerprint, replace=replace)
    except SenderAuthError as exc:
        raise SigningKeyError(str(exc)) from None


def max_payload_bytes(carrier, level, mode, gcm=False, signed=False, ecc=False, stego_key=None):
    """Largest payload: capacity - key blob - nonce - plaintext header - tag (- signature when signed)."""
    cap = F.capacity(carrier)
    sig = signature_size() if signed else 0
    cap = int(cap * (V2.MAX_EMBED_FRACTION if stego_key is None else V3.MAX_EMBED_FRACTION))
    ecc = ecc or stego_key is not None                # v3 always stores Reed-Solomon parity
    C = _container(stego_key)
    blob = C.blob_len(LEVEL_OF[level])
    if ecc:                                          # Reed-Solomon parity: header and body are stored longer
        room = cap - RS.coded_len(blob)
        full, rem = divmod(max(0, room), 255)
        return max(0, full * 223 + max(0, rem - RS.NSYM) - C.sealed_len_for(sig, 0))
    return max(0, cap - blob - C.sealed_len_for(sig, 0))


def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto", gcm=False,
         ct_file=None, sign_key=None, sign_passphrase=None, sig_out=None, ecc=False,
         receiver_pins=None, receiver=None, ek_sig=None, stego_key=None):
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
    signer_obj = None
    if sign_key is not None:                      # fail before anything else: nothing may be left behind
        _need_sign()
        try:
            signer_obj = Signer.from_file(sign_key, sign_passphrase or "")
        except SenderAuthError as exc:
            raise SigningKeyError(str(exc)) from None
    signer = signer_obj.sign if signer_obj else None
    rate, clip = F._read_wav(carrier, BadCarrierError, "carrier")
    payload = file.read_bytes()
    try:
        ek_level, ek_hybrid = ek_file_info(ek)
        _, ek_bytes = read_ek(ek)
        verified_ek = None
        if receiver_pins or receiver:              # F-04: check before any encapsulation
            if not (receiver_pins and receiver):
                raise FacadeError("receiver check needs both the pin store and the receiver name")
            _need_sign()
            try:
                _, verified_ek = verify_receiver_key(ek, receiver_pins, receiver, ek_sig)
            except ReceiverAuthError as exc:
                raise KeyMismatchError(str(exc)) from None
            if verified_ek != ek_bytes:
                raise KeyMismatchError("the receiver key file changed while it was being checked")
    except KeyLayerError:
        raise KeyMismatchError("not a valid key file: %s" % ek) from None
    if ek_level != level:
        raise KeyMismatchError("key level %d does not match level %d" % (ek_level, level))
    if (mode == "hybrid-x25519") != ek_hybrid:
        raise KeyMismatchError("mode %s needs %s key pair" % (
            mode, "a hybrid-x25519" if mode == "hybrid-x25519" else "a classical (not hybrid)"))
    clevel = LEVEL_OF[level]
    C = _container(stego_key)
    written = []
    try:
        sig_len = signature_size() if signer else 0
        try:
            AudioAdapter.check_fits(clip, C.blob_len(clevel), C.sealed_len_for(sig_len, len(payload)), ecc, stego_key)
        except V2.LowPayloadPolicyError as exc:
            raise PayloadTooLargeError(str(exc)) from None
        except A.PayloadTooLargeError:
            raise PayloadTooLargeError(
                "payload too large: %d B file needs %d B (key blob %d B + sealed block %d B), carrier holds %d B"
                % (len(payload), C.blob_len(clevel) + C.sealed_len_for(sig_len, len(payload)), C.blob_len(clevel),
                   C.sealed_len_for(sig_len, len(payload)), A.capacity(clip))) from None
        try:                                       # Uday's glue: key layer call + pack_v2 in one place
            if stego_key is None:
                wire, sealed, k_perm = G.seal(payload, ek_bytes, ek, qkd_key_file, mode, signer, backend=backend)
            else:
                wire, sealed, k_perm = G3.seal(payload, ek_bytes, ek, qkd_key_file, mode, signer,
                                               stego_key=stego_key, backend=backend)
            if verified_ek is not None and read_ek(ek)[1] != verified_ek:
                raise FacadeError("the receiver key file changed while it was being used")
        except QkdKeyFileError:
            raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
        except ContainerError as exc:
            raise FacadeError(str(exc)) from None
        except KeyLayerError as exc:
            raise FacadeError(str(exc)) from None
        seed = () if stego_key is None else (C3.derive_mask_seed(stego_key, ek_bytes),)
        kem_ct = C.read_blob(wire, ek_bytes, clevel, len(sealed), *seed).kem_ct
        if ct_file:                                # the ciphertext leaves the audio: random bytes take its place
            wire = os.urandom(C2.CT_LEN[clevel]) + wire[C2.CT_LEN[clevel]:]
        try:
            stego = AudioAdapter.embed(clip, wire, sealed, k_perm, ek_bytes, ecc, stego_key)
        except A.PayloadTooLargeError as exc:
            raise PayloadTooLargeError(str(exc)) from None
        except A.ClippingError as exc:
            raise BadCarrierError("this carrier is too loud to embed safely: %s" % exc) from None
        except Exception as exc:
            mapped = map_audio_error(exc)
            if mapped is None:
                raise
            raise mapped from None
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
        if signer_obj is not None:
            signer_obj.zeroise()


def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto",
            ct_file=None, verify_key=None, sig_file=None, ek=None, verify=False, pin_store=None, sender=None, ecc=False, stego_key=None, replay_store=None):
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
    C = _container(stego_key)
    verifier = None
    if verify:
        if not pin_store or not sender:
            raise FacadeError("--verify needs --pin-store pins.json and --sender NAME (the sender key you pinned)")
        _need_sign()
        try:
            verifier = PinnedVerifier(PinStore(pin_store), sender).verify
        except SenderAuthError as exc:
            raise BadSignatureError(str(exc)) from None
    _, clip = F._read_wav(stego, BadStegoFileError, "stego file")
    n = C.blob_len(clevel)
    if n > A.capacity(clip):
        raise BadStegoFileError("not a valid stego file")
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    if out.is_dir():                              # refuse before the message id can be used up
        raise FacadeError("the output path is a folder: %s" % out)
    try:
        seed = () if stego_key is None else (C3.derive_mask_seed(stego_key, ek_bytes),)
        blob = C.read_blob(AudioAdapter.read_blob(clip, n, ek_bytes, ecc, stego_key), ek_bytes, clevel,
                           A.capacity(clip) - n, *seed)
    except ContainerError:
        raise BadStegoFileError("not a valid stego file, or not made for this receiver key") from None
    except Exception as exc:
        mapped = map_audio_error(exc)
        if mapped is None:
            raise
        raise mapped from None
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
    cands_keys = {}
    try:
        try:                                       # Uday's glue: candidate keys for every possible mode
            cands, cands_keys = G.receiver_candidates(blob, dk, passphrase, qkd_key_file, backend)
        except QkdKeyFileError:
            raise MissingQkdKeyFileError("the simulated-QKD key file is missing or invalid") from None
        except KeyLayerError as exc:
            raise F._key_error(exc) from None
        except ContainerError:
            raise KeyMismatchError("wrong key or damaged stego file (authentication failed).") from None
        try:
            opened = C.open_with_candidates(blob, cands, AudioAdapter.read_sealed(clip, n, ek_bytes, ecc, stego_key))
        except ContainerError:
            hint = "" if ct_file else " If the file was hidden with --ct-file, pass the same --ct-file."
            if qkd_key_file is None and not hybrid:
                hint += " If it used hybrid-qkdsim, pass --qkd-key-file."
            raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file "
                                   "(authentication failed)." + hint) from None
        except Exception as exc:
            mapped = map_audio_error(exc)
            if mapped is None:
                raise
            raise mapped from None
        guard = None
        try:
            if stego_key is None:
                result = C2.finalize(opened, blob, ek_bytes, verify=verifier, require_signature=verifier is not None)
            else:
                guard = C3.ReplayGuard(replay_store or default_replay_store(dk), ek_bytes)
                result = C3.finalize(opened, blob, ek_bytes, verify=verifier,
                                     require_signature=verifier is not None, guard=guard)

            _deliver(out, result, guard)
        except C2.SignatureError:
            raise BadSignatureError("sender signature is not valid (wrong sender key, unsigned file, or changed file)") from None
        except (C3.ReplayError, C3.ExpiredError, C3.FutureError) as exc:
            raise ReplayRejectedError("message rejected: %s" % exc) from None
        except C3.ReplayStoreError as exc:
            raise FacadeError(str(exc)) from None
        return ExtractResult(out, "valid" if result.verified else "not checked")
    finally:
        for k in cands_keys.values():
            k.zeroise()

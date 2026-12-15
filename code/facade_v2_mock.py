r"""facade_v2_mock.py - MOCK of facade_v2 (D2: build the CLI on mocks first). NO cryptography, NO audio embedding.

Same public functions, same result types and the same errors as facade_v2, so tool_cli_v2.py runs unchanged on either.
The 'stego' is a byte copy of the carrier plus a <stego>.mock side file that holds the payload. Do not use for real data.
Key files hold a fingerprint of the passphrase only so that a wrong passphrase / wrong key can be simulated.
"""
import hashlib
import json
from pathlib import Path

import facade_v2 as R
from facade_v2 import (BadCarrierError, BadSignatureError, BadStegoFileError, BadCtFileError, ExtractResult,
                       FacadeError, HideResult, KeyMismatchError, MissingCtFileError, MissingQkdKeyFileError,
                       MissingSignatureError, PayloadTooLargeError, SigningKeyError, WrongPassphraseError)

MOCK_CAPACITY = 4096
capacity = lambda carrier: MOCK_CAPACITY  # noqa: E731


def _h(*parts):
    return hashlib.sha256(b"|".join(p if isinstance(p, bytes) else str(p).encode() for p in parts)).hexdigest()


def backend_banner(backend="auto"):
    return "MOCK backend - no real cryptography"


active_backend_info = lambda backend="auto": {"name": "mock"}  # noqa: E731


def max_payload_bytes(carrier, level, mode, gcm=False):
    return MOCK_CAPACITY - 64


def _wav_ok(path, exc, what):
    p = Path(path)
    if not p.is_file():
        raise exc("%s not found: %s" % (what, p))
    d = p.read_bytes()
    # fmt chunk: PCM(1), mono(1 channel), 16 bit
    if d[:4] != b"RIFF" or d[8:12] != b"WAVE" or d[20:22] != b"\x01\x00" or d[22:24] != b"\x01\x00" \
            or d[34:36] != b"\x10\x00":
        raise exc("%s must be a 16-bit mono PCM WAV file" % what)
    return d


def keygen(level, out_dir, passphrase, backend="auto", hybrid=False):
    R.F.check_passphrase(passphrase)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    kid = _h("kem", out, level, passphrase)[:16]
    ek, dk = out / ("receiver_%d.ek" % level), out / ("receiver_%d.dk.enc" % level)
    ek.write_text(json.dumps({"mock": "ek", "id": kid, "level": level}))
    dk.write_text(json.dumps({"mock": "dk", "id": kid, "pw": _h("pw", passphrase)}))
    return ek, dk


def sign_keygen(out_dir, passphrase, name="sender_sign"):
    if len(passphrase or "") < 8:
        raise SigningKeyError("The signing-key passphrase must be at least 8 characters.")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    sid = _h("sig", out, passphrase)[:16]
    vk, sk = out / (name + ".vk"), out / (name + ".sk")
    vk.write_text(json.dumps({"mock": "vk", "id": sid}))
    sk.write_text(json.dumps({"mock": "sk", "id": sid, "pw": _h("spw", passphrase)}))
    return vk, sk


def _load(path, what, exc):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        raise exc("not a valid %s file" % what) from None


def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto", gcm=False,
         ct_file=None, sign_key=None, sign_passphrase=None, sig_out=None):
    R.F._check_mode(mode)
    R.F._check_level(level)
    R.F._check_qkd(mode, qkd_key_file)
    carrier, file = Path(carrier), Path(file)
    if not file.is_file():
        raise FacadeError("file to hide not found: %s" % file)
    out = Path(out) if out else carrier.with_name(carrier.stem + "_stego.wav")
    if out.resolve() == carrier.resolve():
        raise FacadeError("the output file must not replace the carrier")
    signer = None
    if sign_key is not None:
        if not Path(sign_key).is_file():
            raise SigningKeyError("signing-key file not found: %s" % sign_key)
        sk = _load(sign_key, "signing-key", SigningKeyError)
        if sk.get("mock") != "sk" or sk.get("pw") != _h("spw", sign_passphrase or ""):
            raise SigningKeyError("Wrong passphrase, or the signing-key file is damaged.")
        signer = sk["id"]
    audio = _wav_ok(carrier, BadCarrierError, "carrier")
    payload = file.read_bytes()
    ekd = _load(ek, "key", KeyMismatchError)
    if ekd.get("mock") != "ek" or ekd.get("level") != level:
        raise KeyMismatchError("key level does not match level %d" % level)
    if len(payload) > MOCK_CAPACITY - 64:
        raise PayloadTooLargeError("payload too large: %d B, mock carrier holds %d B" % (len(payload), MOCK_CAPACITY - 64))
    ct = _h("ct", ekd["id"], len(payload))[:16]
    out.write_bytes(audio)
    meta = {"payload": payload.hex(), "kem": ekd["id"], "mode": mode, "ct": None if ct_file else ct,
            "signer": signer, "qkd": bool(qkd_key_file)}
    Path(str(out) + ".mock").write_text(json.dumps(meta))
    ct_path = sig_path = None
    if ct_file:
        ct_path = Path(ct_file)
        ct_path.write_text(json.dumps({"mock": "ct", "ct": ct}))
    if signer:
        sig_path = Path(sig_out) if sig_out else R.default_sig_path(out)
        sig_path.write_text(json.dumps({"mock": "sig", "signer": signer, "bind": _h("bind", payload)}))
    return HideResult(out, ct_path, sig_path)


def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto",
            ct_file=None, verify_key=None, sig_file=None):
    R.F.check_passphrase(passphrase)
    stego, dk = Path(stego), Path(dk)
    if not dk.is_file():
        raise KeyMismatchError("key file not found: %s" % dk)
    _wav_ok(stego, BadStegoFileError, "stego file")
    side = Path(str(stego) + ".mock")
    if not side.is_file():
        raise BadStegoFileError("not a valid stego file")
    meta = json.loads(side.read_text())
    if meta["mode"] == "hybrid-qkdsim" and (qkd_key_file is None or not Path(qkd_key_file).is_file()):
        raise MissingQkdKeyFileError("hybrid-qkdsim needs the simulated-QKD key file (simulation only)")
    vk_id = None
    if verify_key is not None:
        if not Path(verify_key).is_file():
            raise SigningKeyError("verification-key file not found: %s" % verify_key)
        vk_id = _load(verify_key, "verification-key", SigningKeyError).get("id")
        sig_path = Path(sig_file) if sig_file else R.default_sig_path(stego)
        if not sig_path.is_file():
            raise MissingSignatureError("signature file not found: %s" % sig_path)
    d = _load(dk, "key", KeyMismatchError)
    if d.get("pw") != _h("pw", passphrase):
        raise WrongPassphraseError("Wrong passphrase, or the secret key file is damaged.")
    if ct_file is not None and not Path(ct_file).is_file():
        raise MissingCtFileError("--ct-file not found: %s" % ct_file)
    ct = meta["ct"]
    if ct is None:
        if ct_file is None or not Path(ct_file).is_file():
            raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file (authentication failed). "
                                   "If the file was hidden with --ct-file, pass the same --ct-file.")
        ctd = _load(ct_file, "ciphertext", BadCtFileError)
        ct = ctd.get("ct")
    if d["id"] != meta["kem"] or _h("ct", meta["kem"], len(meta["payload"]) // 2)[:16] != ct:
        raise KeyMismatchError("wrong key, wrong QKD key file, or damaged stego file (authentication failed)")
    if verify_key is not None:
        sig = _load(sig_path, "signature", BadSignatureError)
        if sig.get("signer") != vk_id or meta["signer"] != vk_id:
            raise BadSignatureError("the sender signature is NOT valid for this stego file "
                                    "(wrong sender key, changed file, or missing --ct-file)")
    out = Path(out) if out else stego.with_name(stego.stem + "_extracted.bin")
    out.write_bytes(bytes.fromhex(meta["payload"]))
    return ExtractResult(out, "valid" if verify_key is not None else "not checked")

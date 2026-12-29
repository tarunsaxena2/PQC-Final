r"""Sender signing-key files for Week 5 (V8-2 on the tool side).

    sender_sign.vk   verification key (public): magic PQVK + version + algorithm name + key bytes
    sender_sign.sk   signing key (secret): magic PQSK + header + AES-256-GCM(scrypt(passphrase)) of the key

The ML-DSA operations come from key_layer.signing (liboqs). This module only stores the keys in files.
The .sk file never holds the key in clear; a wrong passphrase and a damaged file give the same error.
Key-file format: agree it with Vaibhav (D1 hand-off) before it is frozen.
"""
import os
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from key_layer import signing as S

VK_MAGIC, SK_MAGIC, VERSION = b"PQVK", b"PQSK", 1
LOG2N = 17
MIN_PASSPHRASE = 12


class SignKeyError(Exception):
    """Clean error: not a key file, wrong passphrase, or damaged file."""


def _alg_bytes(alg):
    b = alg.encode("ascii")
    return bytes([len(b)]) + b


def _split_alg(data, at):
    n = data[at]
    return data[at + 1:at + 1 + n].decode("ascii"), at + 1 + n


def _kdf(passphrase, salt, log2n):
    return Scrypt(salt=salt, length=32, n=1 << log2n, r=8, p=1).derive(passphrase.encode("utf-8"))


def generate(out_dir, passphrase, name="sender_sign", log2n=LOG2N, alg=S.DEFAULT_ALG):
    """Create the key pair. -> (vk_path, sk_path)."""
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise SignKeyError("The signing-key passphrase must be at least %d characters." % MIN_PASSPHRASE)
    vk, sk = S.generate_signing_keys(alg)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    vk_path, sk_path = out / (name + ".vk"), out / (name + ".sk")
    salt, nonce = os.urandom(16), os.urandom(12)
    head = SK_MAGIC + bytes([VERSION, log2n]) + _alg_bytes(alg) + salt + nonce
    blob = head + AESGCM(_kdf(passphrase, salt, log2n)).encrypt(nonce, sk, head)
    vk_path.write_bytes(VK_MAGIC + bytes([VERSION]) + _alg_bytes(alg) + vk)
    sk_path.write_bytes(blob)
    return vk_path, sk_path


def read_vk(path):
    """-> (verification_key bytes, algorithm)."""
    try:
        data = Path(path).read_bytes()
        if data[:4] != VK_MAGIC or data[4] != VERSION:
            raise ValueError
        alg, at = _split_alg(data, 5)
        vk = data[at:]
        if not vk:
            raise ValueError
        return vk, alg
    except (ValueError, IndexError, UnicodeDecodeError):
        raise SignKeyError("not a valid verification-key file") from None


def read_sk(path, passphrase):
    """-> (signing_key bytes, algorithm). Wrong passphrase and damage are not told apart."""
    try:
        data = Path(path).read_bytes()
        if data[:4] != SK_MAGIC or data[4] != VERSION:
            raise ValueError
        log2n = data[5]
        alg, at = _split_alg(data, 6)
        salt, nonce = data[at:at + 16], data[at + 16:at + 28]
        head, body = data[:at + 28], data[at + 28:]
        if len(salt) != 16 or len(nonce) != 12 or not 10 <= log2n <= 20:
            raise ValueError
    except (ValueError, IndexError, UnicodeDecodeError):
        raise SignKeyError("not a valid signing-key file") from None
    try:
        return AESGCM(_kdf(passphrase, salt, log2n)).decrypt(nonce, body, head), alg
    except InvalidTag:
        raise SignKeyError("Wrong passphrase, or the signing-key file is damaged.") from None

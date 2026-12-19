"""container_v2_glue.py - where container v2 meets the key layer (Vaibhav's handoff API). Owner: Uday.

Only this file knows the key layer calls: sender_session_keys, receiver_candidate_keys and the exceptions
KeyLayerError, DkStorageError, QkdKeyFileError. key_layer is imported lazily, so the container tests need no liboqs.
The facade passes Signer.sign as `signer` and PinnedVerifier.verify as `verify` (both take plain message bytes).
ek = the exact bytes of the receiver's public key file (.ek); hide and extract must use identical bytes.
"""
import container_v2 as v2
from container_header import MODE_NAMES, ContainerError

MODE_ID = {name: mode for mode, name in MODE_NAMES.items()}      # 'pqc' -> 0, 'hybrid-x25519' -> 1, ...
LEVEL_OF_KEM_CT = {768: 1, 1088: 2, 1568: 3}


def _bk(backend):
    """Pass `backend` to the key layer only when given (Tarun: added so --backend still works; default unchanged)."""
    return {} if backend in (None, "auto") else {"backend": backend}


def split_session_ct(ct, mode_name):
    """Key layer ct -> (level, kem_ct, slot32). hybrid-x25519: ct = ML-KEM ct (1088) + X25519 public key (32)."""
    ct = bytes(ct)
    if mode_name == "hybrid-x25519":
        if len(ct) != v2.CT_LEN[2] + v2.SLOT_LEN:
            raise ContainerError("bad ciphertext length")
        return 2, ct[:v2.CT_LEN[2]], ct[v2.CT_LEN[2]:]
    if len(ct) not in LEVEL_OF_KEM_CT:
        raise ContainerError("bad ciphertext length")
    return LEVEL_OF_KEM_CT[len(ct)], ct, None


def seal(payload, ek, ek_path, qkd_keyfile=None, mode=None, signer=None, backend=None):
    """hide side. Returns (key_blob_wire, sealed_block, k_perm). k_perm places the sealed block in the audio."""
    import key_layer as kl
    ct, keys, mode_name = kl.sender_session_keys(ek_path, mode=mode, qkd_keyfile=qkd_keyfile, **_bk(backend))
    try:
        level, kem_ct, slot32 = split_session_ct(ct, mode_name)
        k_aes, k_perm = keys.pair()
        wire, sealed = v2.pack_v2(payload, k_aes, level, MODE_ID[mode_name], kem_ct, ek,
                                  slot32=slot32, signer=signer)
        return wire, sealed, k_perm
    finally:
        keys.zeroise()


def receiver_candidates(blob, dk_path, passphrase, qkd_keyfile=None, backend=None):
    """extract side. Returns ([(mode_id, k_aes, k_perm), ...], raw candidates for zeroising)."""
    import key_layer as kl
    cands = None
    for ct in (blob.kem_ct + blob.slot32, blob.kem_ct):          # hybrid key pair first, then plain pair
        try:
            cands = kl.receiver_candidate_keys(dk_path, passphrase, ct, qkd_keyfile=qkd_keyfile, **_bk(backend))
            break
        except (kl.DkStorageError, kl.QkdKeyFileError):
            raise                                                # a wrong passphrase must not look like damage
        except kl.KeyLayerError:
            continue
    if cands is None:
        raise ContainerError(v2._FAIL) from None
    out = []
    for name, keys in cands.items():
        k_aes, k_perm = keys.pair()
        out.append((MODE_ID[name], k_aes, k_perm))
    return out, cands


def open_container(wire, read_sealed, ek, level, max_sealed, dk_path, passphrase,
                   qkd_keyfile=None, verify=None, require_signature=False, backend=None):
    """extract side: key blob, candidate keys, GCM, then signature. Returns container_v2.Result."""
    blob = v2.read_blob(wire, ek, level, max_sealed)
    cand_list, cands = receiver_candidates(blob, dk_path, passphrase, qkd_keyfile, backend)
    try:
        opened = v2.open_with_candidates(blob, cand_list, read_sealed)
        return v2.finalize(opened, blob, ek, verify, require_signature)
    finally:
        for keys in cands.values():
            keys.zeroise()
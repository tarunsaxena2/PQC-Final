
"""container_v3_glue.py - container v3 + key layer. Reuses the v2 glue helpers (split_session_ct, MODE_ID,
receiver_candidates), adds the stego key, the replay guard and the clock."""
import container_v2_glue as g2
import container_v3 as v3


def _kw(backend):
    return {} if backend is None else {"backend": backend}


def seal(payload, ek, ek_path, qkd_keyfile=None, mode=None, signer=None, stego_key=b"", now=None, backend=None):
    """hide side. Returns (key_blob_wire, sealed_block, k_perm)."""
    import key_layer as kl

    ct, keys, mode_name = kl.sender_session_keys(
        ek_path, mode=mode, qkd_keyfile=qkd_keyfile, **_kw(backend)
    )
    try:
        level, kem_ct, slot32 = g2.split_session_ct(ct, mode_name)
        k_aes, k_perm = keys.pair()

        mask_seed = v3.derive_mask_seed(stego_key, ek)
        wire, sealed = v3.pack_v3(
            payload, k_aes, level, g2.MODE_ID[mode_name], kem_ct, ek,
            slot32=slot32, signer=signer, mask_seed=mask_seed, now=now
        )
        return wire, sealed, k_perm
    finally:
        keys.zeroise()


def open_container(wire, read_sealed, ek, level, max_sealed, dk_path, passphrase, qkd_keyfile=None,
                   verify=None, require_signature=False, stego_key=b"", guard=None, now=None, backend=None):
    """extract side. Returns container_v3.Result; the caller writes the file, then calls guard.commit()."""
    mask_seed = v3.derive_mask_seed(stego_key, ek)
    blob = v3.read_blob(wire, ek, level, max_sealed, mask_seed)

    cand_list, cands = g2.receiver_candidates(
        blob, dk_path, passphrase, qkd_keyfile, **_kw(backend)
    )
    try:
        opened = v3.open_with_candidates(blob, cand_list, read_sealed)
        return v3.finalize(opened, blob, ek, verify, require_signature, guard, now)
    finally:
        for keys in cands.values():
            keys.zeroise()


def body_reader(extract_body_v3, stego, stego_key, header_len, candidate_errors, ecc=True):
    """Adapter for open_with_candidates."""
    def read_sealed(k_perm, n):
        try:
            return extract_body_v3(
                stego, k_perm, stego_key, header_len, n, ecc=ecc
            )
        except candidate_errors:
            raise v3.ContainerError(v3._FAIL) from None

    return read_sealed

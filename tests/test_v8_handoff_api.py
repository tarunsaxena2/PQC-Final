"""Week 5 handoff API: per-mode K_AES / K_perm for Uday, verify(message, signature) for Tarun and Uday."""
import os
import pytest
from key_layer import (DkStorageError, KeyLayerError, PinnedVerifier, PinStore, SenderAuthError, Signer,
                       container_message, generate_receiver_keys, receiver_candidate_keys, sender_session_keys,
                       write_qkd_keyfile)
from key_layer import sender_auth as A

PW = "a long passphrase"
needs_dsa = pytest.mark.skipif(not A.available(), reason="liboqs ML-DSA-65 is not available")


def _pair(tmp_path, name, hybrid):
    return generate_receiver_keys(768, tmp_path / name, PW, backend="pure-python", log2n=10, hybrid=hybrid)


# ---- K_AES (32 B) and K_perm (16 B) per mode ---------------------------------------------------
def test_pqc_mode_sender_and_receiver_agree(tmp_path):
    info = _pair(tmp_path, "p", False)
    ct, keys, mode = sender_session_keys(info["ek_path"], backend="pure-python")
    assert mode == "pqc" and len(ct) == 1088
    cands = receiver_candidate_keys(info["dk_path"], PW, ct, backend="pure-python")
    assert list(cands) == ["pqc"]
    assert cands["pqc"].pair() == keys.pair()
    k_aes, k_perm = keys.pair()
    assert len(k_aes) == 32 and len(k_perm) == 16


def test_hybrid_x25519_mode(tmp_path):
    info = _pair(tmp_path, "h", True)
    ct, keys, mode = sender_session_keys(info["ek_path"], backend="pure-python")
    assert mode == "hybrid-x25519" and len(ct) == 1120
    cands = receiver_candidate_keys(info["dk_path"], PW, ct, backend="pure-python")
    assert list(cands) == ["hybrid-x25519"] and cands["hybrid-x25519"].pair() == keys.pair()


def test_hybrid_qkdsim_mode_and_missing_keyfile(tmp_path):
    info = _pair(tmp_path, "q", False)
    qf = tmp_path / "sim.key"
    write_qkd_keyfile(qf)
    ct, keys, mode = sender_session_keys(info["ek_path"], "hybrid-qkdsim", qf, backend="pure-python")
    assert mode == "hybrid-qkdsim"
    cands = receiver_candidate_keys(info["dk_path"], PW, ct, qkd_keyfile=qf, backend="pure-python")
    assert list(cands) == ["pqc", "hybrid-qkdsim"]                      # candidates the container tries in order
    assert cands["hybrid-qkdsim"].pair() == keys.pair()
    assert cands["pqc"].pair() != keys.pair()                           # the wrong candidate gives different keys
    no_file = receiver_candidate_keys(info["dk_path"], PW, ct, backend="pure-python")
    assert list(no_file) == ["pqc"] and no_file["pqc"].pair() != keys.pair()   # T11: cannot reach the sender's keys
    with pytest.raises(KeyLayerError):
        sender_session_keys(info["ek_path"], "hybrid-qkdsim", None, backend="pure-python")
    with pytest.raises(KeyLayerError):
        receiver_candidate_keys(info["dk_path"], PW, ct, qkd_keyfile=tmp_path / "missing.key", backend="pure-python")


def test_modes_give_different_keys_for_the_same_secret(tmp_path):
    info = _pair(tmp_path, "m", False)
    qf = tmp_path / "sim.key"
    write_qkd_keyfile(qf)
    ct, _, _ = sender_session_keys(info["ek_path"], backend="pure-python")
    c = receiver_candidate_keys(info["dk_path"], PW, ct, qkd_keyfile=qf, backend="pure-python")
    assert c["pqc"].pair() != c["hybrid-qkdsim"].pair()


def test_mode_and_key_file_must_match(tmp_path):
    plain, hyb = _pair(tmp_path, "a", False), _pair(tmp_path, "b", True)
    with pytest.raises(KeyLayerError):
        sender_session_keys(plain["ek_path"], "hybrid-x25519", backend="pure-python")
    with pytest.raises(KeyLayerError):
        sender_session_keys(hyb["ek_path"], "pqc", backend="pure-python")
    with pytest.raises(KeyLayerError):
        sender_session_keys(plain["ek_path"], "rsa", backend="pure-python")


def test_wrong_passphrase_wrong_key_and_bad_ct_fail_cleanly(tmp_path):
    a, b = _pair(tmp_path, "a", False), _pair(tmp_path, "b", False)
    ct, keys, _ = sender_session_keys(a["ek_path"], backend="pure-python")
    with pytest.raises(DkStorageError):
        receiver_candidate_keys(a["dk_path"], "not the passphrase", ct, backend="pure-python")
    other = receiver_candidate_keys(b["dk_path"], PW, ct, backend="pure-python")["pqc"]
    assert other.pair() != keys.pair()                                    # another receiver derives other keys
    with pytest.raises(KeyLayerError):
        receiver_candidate_keys(a["dk_path"], PW, ct[:-1], backend="pure-python")
    bad = bytearray(ct); bad[5] ^= 1
    assert receiver_candidate_keys(a["dk_path"], PW, bytes(bad), backend="pure-python")["pqc"].pair() != keys.pair()


def test_every_session_is_fresh(tmp_path):
    info = _pair(tmp_path, "f", False)
    seen = {sender_session_keys(info["ek_path"], backend="pure-python")[1].pair() for _ in range(5)}
    assert len(seen) == 5


# ---- verify(message, signature) -> bool against the pinned key -----------------------------------
@needs_dsa
def test_signer_and_pinned_verifier(tmp_path):
    info = A.generate_sender_keys(tmp_path / "s", PW, log2n=10)
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", info["vk_path"], info["fingerprint"])
    msg = container_message(os.urandom(1127), os.urandom(12), os.urandom(1216))
    with Signer.from_file(info["sk_path"], PW) as s:
        sig = s.sign(msg)
        assert len(sig) == s.signature_size == 3309
    v = PinnedVerifier(store, "alice")
    assert v.verify(msg, sig) is True and v.fingerprint == info["fingerprint"]
    assert v.verify(msg + b"x", sig) is False
    assert v.verify(msg, sig[:-1]) is False and v.verify(msg, b"") is False
    flipped = bytearray(sig); flipped[7] ^= 1
    assert v.verify(msg, bytes(flipped)) is False
    v.verify_or_raise(msg, sig)
    with pytest.raises(SenderAuthError, match="not valid"):
        v.verify_or_raise(msg + b"x", sig)
    with pytest.raises(SenderAuthError, match="wrong length"):
        v.verify_or_raise(msg, sig[:-1])
    with pytest.raises(SenderAuthError):
        s.sign(msg)                                                       # key was wiped on exit


@needs_dsa
def test_pinned_verifier_rejects_other_senders_and_unknown_names(tmp_path):
    alice = A.generate_sender_keys(tmp_path / "a", PW, log2n=10)
    mallory = A.generate_sender_keys(tmp_path / "m", PW, log2n=10)
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", alice["vk_path"], alice["fingerprint"])
    msg = b"anything the container wants signed"
    with Signer.from_file(mallory["sk_path"], PW) as s:
        forged = s.sign(msg)
    assert PinnedVerifier(store, "alice").verify(msg, forged) is False    # a valid signature, but not by the pinned key
    with pytest.raises(SenderAuthError, match="no pinned key"):
        PinnedVerifier(store, "bob")
    assert PinnedVerifier(tmp_path / "pins.json", "alice").alg == "ML-DSA-65"   # a path works too


@needs_dsa
def test_message_signatures_are_domain_separated(tmp_path):
    info = A.generate_sender_keys(tmp_path, PW, log2n=10)
    alg, vk = A.load_verification_key(info["vk_path"])
    _, sk = A.load_signing_key(info["sk_path"], PW)
    hdr, nonce, ek = os.urandom(100), os.urandom(12), os.urandom(50)
    sig = A.sign_message(bytes(sk), alg, A.container_message(hdr, nonce, ek))
    assert A.verify_message(vk, alg, A.container_message(hdr, nonce, ek), sig)
    assert not A.verify_container(vk, alg, hdr, nonce, ek, sig)           # not interchangeable with sign_container
    assert not A.verify_message(vk, alg, A.container_message(hdr, nonce, os.urandom(50)), sig)


def test_container_message_is_unambiguous():
    a = container_message(b"AB", b"C", b"ek")
    assert a != container_message(b"A", b"BC", b"ek") and a != container_message(b"AB", b"C", b"ek2")
    with pytest.raises(SenderAuthError):
        container_message(b"", b"n", b"ek")

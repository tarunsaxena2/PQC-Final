"""Week 5 (V8-2): sender authentication with ML-DSA - sign, verify, key files, fingerprints, pinning."""
import os
import pytest
from key_layer import sender_auth as A
from key_layer.sender_auth import PinStore, SenderAuthError

pytestmark = pytest.mark.skipif(not A.available(), reason="liboqs ML-DSA-65 is not available")

PW = "a long passphrase"
HEADER = os.urandom(1127)          # stands in for the container v2 header bytes
NONCE = os.urandom(12)
EK = os.urandom(1216)              # stands in for the receiver's public key file content


@pytest.fixture()
def sender(tmp_path):
    return A.generate_sender_keys(tmp_path / "s", PW, log2n=10)


def _keys(info):
    alg, vk = A.load_verification_key(info["vk_path"])
    _, sk = A.load_signing_key(info["sk_path"], PW)
    return alg, vk, bytes(sk)


@pytest.mark.parametrize("alg", [a for a in A.SIG_ALGS if A.available(a)])
def test_roundtrip_and_sizes_for_every_parameter_set(tmp_path, alg):
    info = A.generate_sender_keys(tmp_path, PW, alg=alg, log2n=10)
    a, vk, sk = _keys(info)
    assert a == alg and len(vk) == A.SIG_ALGS[alg][1] and len(sk) == A.SIG_ALGS[alg][2]
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    assert len(sig) == A.signature_size(alg) == A.SIG_ALGS[alg][3]
    assert A.verify_container(vk, alg, HEADER, NONCE, EK, sig)


def test_wrong_key_is_rejected(sender, tmp_path):
    alg, vk, sk = _keys(sender)
    other = A.generate_sender_keys(tmp_path / "o", PW, log2n=10)
    _, vk2, _ = _keys(other)
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    assert not A.verify_container(vk2, alg, HEADER, NONCE, EK, sig)


def test_any_changed_input_is_rejected(sender):
    alg, vk, sk = _keys(sender)
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    flip = lambda b, i: b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]
    assert not A.verify_container(vk, alg, flip(HEADER, 0), NONCE, EK, sig)          # first header byte
    assert not A.verify_container(vk, alg, flip(HEADER, 2), NONCE, EK, sig)          # mode byte position
    assert not A.verify_container(vk, alg, flip(HEADER, 600), NONCE, EK, sig)        # inside the KEM ciphertext
    assert not A.verify_container(vk, alg, flip(HEADER, len(HEADER) - 1), NONCE, EK, sig)
    assert not A.verify_container(vk, alg, HEADER + b"\x00", NONCE, EK, sig)         # appended byte
    assert not A.verify_container(vk, alg, HEADER, flip(NONCE, 5), EK, sig)
    assert not A.verify_container(vk, alg, HEADER, NONCE, flip(EK, 100), sig)        # another receiver
    for i in (0, 10, len(sig) // 2, len(sig) - 1):
        assert not A.verify_container(vk, alg, HEADER, NONCE, EK, flip(sig, i))


def test_garbage_input_gives_false_not_an_exception(sender):
    alg, vk, sk = _keys(sender)
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    assert not A.verify_container(vk, alg, HEADER, NONCE, EK, b"short")
    assert not A.verify_container(vk, alg, HEADER, NONCE, EK, sig + b"\x00")
    assert not A.verify_container(b"bad", alg, HEADER, NONCE, EK, sig)
    assert not A.verify_container(vk, alg, b"", NONCE, EK, sig)
    assert not A.verify_container(vk, "ML-DSA-44", HEADER, NONCE, EK, sig)           # wrong algorithm


def test_bad_algorithm_and_bad_signing_key_fail_cleanly(sender):
    alg, vk, sk = _keys(sender)
    with pytest.raises(SenderAuthError):
        A.signed_message("RSA-2048", HEADER, NONCE, EK)
    with pytest.raises(SenderAuthError):
        A.sign_container(b"not a key", alg, HEADER, NONCE, EK)


def test_key_files_roundtrip_and_errors(tmp_path, sender):
    assert sender["vk_path"].exists() and sender["sk_path"].exists()
    assert sender["vk_path"].read_bytes()[:4] == b"PQSV" and sender["sk_path"].read_bytes()[:4] == b"PQSK"
    assert sender["fingerprint"] == A.fingerprint(*_keys(sender)[:2])
    with pytest.raises(SenderAuthError, match="wrong passphrase"):
        A.load_signing_key(sender["sk_path"], "not the passphrase")
    raw = sender["sk_path"].read_bytes()
    bad = tmp_path / "bad.sigsk.enc"
    bad.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    with pytest.raises(SenderAuthError, match="wrong passphrase or damaged"):
        A.load_signing_key(bad, PW)
    hdr = tmp_path / "hdr.sigsk.enc"
    hdr.write_bytes(raw[:10] + bytes([raw[10] ^ 1]) + raw[11:])          # header is authenticated data
    with pytest.raises(SenderAuthError):
        A.load_signing_key(hdr, PW)
    for junk in (b"", b"PQSV", os.urandom(50)):
        p = tmp_path / "junk"
        p.write_bytes(junk)
        with pytest.raises(SenderAuthError):
            A.load_verification_key(p)
        with pytest.raises(SenderAuthError):
            A.load_signing_key(p, PW)
    with pytest.raises(SenderAuthError):
        A.load_verification_key(tmp_path / "missing.sigvk")
    with pytest.raises(SenderAuthError):
        A.load_signing_key(sender["vk_path"], PW)                          # public file given as private


def test_short_passphrase_and_overwrite_rules(tmp_path, sender):
    with pytest.raises(SenderAuthError):
        A.generate_sender_keys(tmp_path / "x", "short", log2n=10)
    with pytest.raises(SenderAuthError):
        A.generate_sender_keys(tmp_path / "s", PW, log2n=10)               # already exists
    A.generate_sender_keys(tmp_path / "s", PW, log2n=10, overwrite=True)


def test_fingerprint_shape_and_algorithm_binding():
    vk = os.urandom(1952)
    fp = A.fingerprint("ML-DSA-65", vk)
    assert len(fp.split("-")) == 8 and all(len(x) == 4 for x in fp.split("-"))
    assert A.fingerprint("ML-DSA-65", vk) != A.fingerprint("ML-DSA-44", vk)
    assert A.fingerprint("ML-DSA-65", vk) != A.fingerprint("ML-DSA-65", os.urandom(1952))


# ---- pinning ---------------------------------------------------------------------------------
def test_pin_requires_the_right_fingerprint(tmp_path, sender):
    store = PinStore(tmp_path / "pins.json")
    with pytest.raises(SenderAuthError, match="nothing was pinned"):
        store.add("alice", sender["vk_path"], "0000-0000-0000-0000-0000-0000-0000-0000")
    assert store.names() == [] and not (tmp_path / "pins.json").exists()
    fp = store.add("alice", sender["vk_path"], sender["fingerprint"].upper())
    assert fp == sender["fingerprint"] and store.names() == ["alice"]


def test_pins_persist_and_detect_damage(tmp_path, sender):
    path = tmp_path / "pins.json"
    PinStore(path).add("alice", sender["vk_path"], sender["fingerprint"])
    again = PinStore(path)
    assert again.names() == ["alice"] and again.fingerprint_of("alice") == sender["fingerprint"]
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(sender["fingerprint"], "0000-0000-0000-0000-0000-0000-0000-0000"), encoding="utf-8")
    with pytest.raises(SenderAuthError, match="damaged"):
        PinStore(path)
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(SenderAuthError):
        PinStore(path)


def test_swapped_key_is_a_hard_failure(tmp_path, sender):
    alg, vk, sk = _keys(sender)
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", sender["vk_path"], sender["fingerprint"])
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    A.verify_pinned(store, "alice", HEADER, NONCE, EK, sig)                   # genuine sender passes
    attacker = A.generate_sender_keys(tmp_path / "atk", PW, log2n=10)
    _, avk, ask = _keys(attacker)
    forged = A.sign_container(ask, alg, HEADER, NONCE, EK)
    assert A.verify_container(avk, alg, HEADER, NONCE, EK, forged)            # valid, but only for the attacker's key
    with pytest.raises(SenderAuthError, match="not valid"):
        A.verify_pinned(store, "alice", HEADER, NONCE, EK, forged)            # pinned key rejects it
    with pytest.raises(SenderAuthError, match="does not match the pinned key"):
        store.check_key_file("alice", attacker["vk_path"])                    # attacker's key file is refused
    store.check_key_file("alice", sender["vk_path"])


def test_unknown_name_wrong_length_and_name_rules(tmp_path, sender):
    alg, vk, sk = _keys(sender)
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", sender["vk_path"], sender["fingerprint"])
    sig = A.sign_container(sk, alg, HEADER, NONCE, EK)
    with pytest.raises(SenderAuthError, match="no pinned key"):
        A.verify_pinned(store, "bob", HEADER, NONCE, EK, sig)
    with pytest.raises(SenderAuthError, match="wrong length"):
        A.verify_pinned(store, "alice", HEADER, NONCE, EK, sig[:-1])
    for bad in ("", "a b", "../x", "a/b"):
        with pytest.raises(SenderAuthError):
            store.add(bad, sender["vk_path"], sender["fingerprint"])


def test_replace_and_remove(tmp_path, sender):
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", sender["vk_path"], sender["fingerprint"])
    other = A.generate_sender_keys(tmp_path / "o", PW, log2n=10)
    with pytest.raises(SenderAuthError, match="already pinned"):
        store.add("alice", other["vk_path"], other["fingerprint"])
    store.add("alice", other["vk_path"], other["fingerprint"], replace=True)
    assert store.fingerprint_of("alice") == other["fingerprint"]
    store.remove("alice")
    assert store.names() == []
    with pytest.raises(SenderAuthError):
        store.remove("alice")


def test_no_secret_in_the_pin_store(tmp_path, sender):
    alg, vk, sk = _keys(sender)
    store = PinStore(tmp_path / "pins.json")
    store.add("alice", sender["vk_path"], sender["fingerprint"])
    raw = (tmp_path / "pins.json").read_bytes()
    assert sk[:32] not in raw and b"sigsk" not in raw

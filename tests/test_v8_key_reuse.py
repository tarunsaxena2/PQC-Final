"""Week 5 D3: nonce / key-reuse checks (V8-3). Fresh KEM encapsulation every time, separate keys,
unique AEAD nonces, and domain separation between the two ML-DSA signature uses."""
import os
import pytest
from key_layer import derive_keys_v2, encapsulate_to_file_key, generate_receiver_keys
from key_layer import hybrid_x25519 as H
from key_layer.selector import select_backend
from backends_util import backend_levels

PW = "a long passphrase"
N = 25


@pytest.mark.parametrize("name,level", backend_levels())
def test_fresh_encapsulation_every_time(name, level):
    b = select_backend(name, level)
    ek, dk = b.keygen(level)
    cts, sss = set(), set()
    for _ in range(N):
        ct, ss = b.encaps(ek)
        cts.add(bytes(ct)); sss.add(bytes(ss))
    assert len(cts) == N and len(sss) == N                 # no repeated ciphertext, no repeated secret


def test_hybrid_fresh_encapsulation_and_ephemeral_x25519():
    b = select_backend("auto", 768)
    ek, _ = H.keygen(b)
    out = [H.encaps(ek, b) for _ in range(N)]
    assert len({bytes(ct) for ct, _ in out}) == N and len({bytes(ss) for _, ss in out}) == N
    assert len({bytes(ct)[-32:] for ct, _ in out}) == N    # a new ephemeral X25519 key every message


def test_file_level_encapsulation_is_fresh(tmp_path):
    info = generate_receiver_keys(768, tmp_path, PW, backend="pure-python", log2n=10)
    seen = set()
    for _ in range(5):
        ct, ss, _, _ = encapsulate_to_file_key(info["ek_path"], backend="pure-python")
        seen.add(bytes(ct))
    assert len(seen) == 5


def test_new_session_gives_new_keys_for_every_purpose():
    b = select_backend("auto", 768)
    ek, _ = b.keygen(768)
    a = derive_keys_v2(bytes(b.encaps(ek)[1]))
    c = derive_keys_v2(bytes(b.encaps(ek)[1]))
    for n in ("k_aes", "k_perm", "k_mac", "k_hdr", "k_sync"):
        assert bytes(getattr(a, n)) != bytes(getattr(c, n))


def test_signing_key_is_independent_of_the_session_secret():
    from key_layer import sender_auth as A
    if not A.available():
        pytest.skip("ML-DSA not available")
    import inspect
    # derive_keys_v2 has no signing label and sender_auth never receives ss: nothing links them.
    from key_layer.keys_v2 import LABELS
    assert "sign" not in LABELS
    assert "ss" not in inspect.signature(A.sign_container).parameters


def test_gcm_nonces_are_unique_per_message():
    c = pytest.importorskip("container_crypto")
    from container_header import Header, MODE_PQC, ct_len
    keys = os.urandom(64)
    body_len = c.body_length(40, gcm=True)
    nonces = set()
    for _ in range(300):
        h = Header(level=2, mode=MODE_PQC, kem_ct=os.urandom(ct_len(2, MODE_PQC)), body_len=body_len, gcm=True)
        body = c.pack_bytes(b"x" * 40, keys, h)
        nonces.add(body[:c.NONCE_LEN])
    assert len(nonces) == 300


def test_v7_ek_signature_cannot_be_replayed_as_a_container_signature():
    from key_layer import sender_auth as A, signing as S
    if not (A.available() and S.available()):
        pytest.skip("ML-DSA not available")
    assert A.DOMAIN_V2 != S.DOMAIN
    vk, sk = S.generate_signing_keys()
    b = select_backend("auto", 768)
    ek, _ = b.keygen(768)
    ek_sig = S.sign_ek(sk, ek, 768)
    for header in (b"\x00" * 20, S.message_for(ek, 768)):
        assert not A.verify_container(vk, "ML-DSA-65", header, b"\x00" * 12, ek, ek_sig)

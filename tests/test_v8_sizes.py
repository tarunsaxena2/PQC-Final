"""Week 5 D4: the v2 size model (FIPS sizes and the container overhead arithmetic)."""
import pytest
from key_layer import sizes_v2 as Z
from key_layer.sender_auth import SIG_ALGS, available


def test_v1_overhead_matches_the_known_header_sizes():
    assert Z.overhead_v1(1088)["header"] == 1099          # ML-KEM-768 header (v7 container)
    assert Z.overhead_v1(1120)["header"] == 1131          # hybrid-x25519 header
    assert Z.overhead_v1(1088)["body_fixed"] == 48        # IV 16 + HMAC 32


def test_v2_overhead_arithmetic():
    o = Z.overhead_v2(1120, "ML-DSA-65")
    assert o["header"] == 1 + 1 + 1 + 1120 + 4 and o["signature"] == 2 + 3309 and o["body_fixed"] == 28
    assert o["total"] == o["header"] + o["signature"] + o["body_fixed"] == 4466
    assert o["pct_of_capacity"] == round(100 * 4466 / 51652, 2)
    assert Z.overhead_v2(1120, None)["signature"] == 0


def test_signature_sizes_are_the_fips_204_values():
    assert {k: v[3] for k, v in SIG_ALGS.items()} == {"ML-DSA-44": 2420, "ML-DSA-65": 3309, "ML-DSA-87": 4627}
    assert {k: v[1] for k, v in SIG_ALGS.items()} == {"ML-DSA-44": 1312, "ML-DSA-65": 1952, "ML-DSA-87": 2592}


@pytest.mark.skipif(not available(), reason="liboqs ML-DSA is not available")
def test_sizes_agree_with_liboqs():
    import oqs
    for alg, (_i, vk, sk, sig) in SIG_ALGS.items():
        if alg in oqs.get_enabled_sig_mechanisms():
            with oqs.Signature(alg) as s:
                d = s.details
                assert (d["length_public_key"], d["length_secret_key"], d["length_signature"]) == (vk, sk, sig)


def test_layout_file_is_read_and_changes_the_numbers(tmp_path):
    lay = Z.load_layout(None)
    assert lay["assumed"] is True
    lay["v2"]["gcm_nonce"] = 0
    assert Z.overhead_v2(1088, None, lay)["body_fixed"] == 16
    import json
    p = tmp_path / "l.json"; p.write_text(json.dumps(lay), encoding="utf-8")
    assert Z.load_layout(p)["v2"]["gcm_nonce"] == 0


def test_markdown_table_contains_every_scheme_and_algorithm():
    t = Z.byte_table_markdown()
    for name in Z.KEM_SIZES:
        assert name in t
    for alg in SIG_ALGS:
        assert alg in t
    assert "ASSUMED" in t

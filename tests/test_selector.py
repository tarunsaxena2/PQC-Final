import pytest
from key_layer import KeyLayerError
from key_layer.selector import (DK_FIPS, DK_SEED, active_backend_info, available_backends,
                                backend_banner, select_backend)
from backends_util import AVAILABLE, need


def test_auto_is_liboqs_only():                        # F-13: no silent fallback
    if "liboqs" in AVAILABLE:
        assert select_backend("auto", 768).name == "liboqs"
    else:
        with pytest.raises(KeyLayerError):
            select_backend("auto", 768)


def test_openssl_never_chosen_by_auto():
    need("liboqs")
    for lv in (512, 768, 1024):
        assert select_backend("auto", lv).name != "openssl"


def test_unknown_backend_and_level():
    with pytest.raises(KeyLayerError):
        select_backend("nope", 768)
    with pytest.raises(KeyLayerError):
        select_backend("auto", 999)


def test_openssl_has_no_512():
    need("openssl")
    with pytest.raises(KeyLayerError):
        select_backend("openssl", 512)


def test_label_says_not_liboqs_for_other_backends():
    b = select_backend("pure-python", 768)
    assert not b.headline and b.label.startswith("NOT the liboqs result")
    assert "pure-python" in backend_banner(b)
    info = active_backend_info(b)
    assert info["headline_result"] is False and info["dk_format"] == "fips203"


def test_liboqs_is_headline_when_present():
    b = need("liboqs")
    assert b.headline and b.label == "liboqs"


def test_dk_formats():
    assert select_backend("pure-python", 768).dk_format == DK_FIPS
    if "openssl" in AVAILABLE:
        assert select_backend("openssl", 768).dk_format == DK_SEED

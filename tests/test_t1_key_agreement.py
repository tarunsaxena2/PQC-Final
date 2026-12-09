"""T1: key agreement at ML-KEM-512 / 768 / 1024 on every available back-end."""
import pytest
from key_layer import FIPS203_SIZES
from key_layer.selector import select_backend
from backends_util import backend_levels


@pytest.mark.parametrize("name,level", backend_levels())
def test_t1_agreement_and_sizes(name, level):
    b = select_backend(name, level)
    ek, dk = b.keygen(level)
    ct, ss1 = b.encaps(ek)
    assert b.decaps(dk, ct) == ss1
    assert len(ek) == FIPS203_SIZES[level][0] and len(ct) == FIPS203_SIZES[level][2] and len(ss1) == 32
    if b.name != "openssl":
        assert len(dk) == FIPS203_SIZES[level][1]

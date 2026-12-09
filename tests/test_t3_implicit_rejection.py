"""T3: a corrupted ciphertext gives a different secret and no exception."""
import pytest
from key_layer.selector import select_backend
from backends_util import backend_levels


@pytest.mark.parametrize("name,level", backend_levels())
@pytest.mark.parametrize("pos", [0, 100, -1])
def test_t3_implicit_rejection(name, level, pos):
    b = select_backend(name, level)
    ek, dk = b.keygen(level)
    ct, ss = b.encaps(ek)
    bad = bytearray(ct)
    bad[pos] ^= 0x01
    ss_bad = b.decaps(dk, bytes(bad))             # must not raise
    assert len(ss_bad) == 32 and ss_bad != ss
    assert b.decaps(dk, bytes(bad)) == ss_bad     # rejection key is deterministic

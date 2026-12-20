"""liboqs-python that cannot build liboqs (no CMake / MSVC) calls SystemExit on import. It must not stop pytest or the tool."""
import importlib.abc
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from key_layer import oqs_probe, selector, sender_auth, signing  # noqa: E402


class _Broken(importlib.abc.MetaPathFinder):
    """Makes `import oqs` behave like liboqs-python without a compiler."""
    calls = 0

    def find_spec(self, name, path=None, target=None):
        if name == "oqs":
            _Broken.calls += 1
            raise SystemExit(1)
        return None


@pytest.fixture
def broken_oqs(monkeypatch):
    monkeypatch.delitem(sys.modules, "oqs", raising=False)
    monkeypatch.setattr(sys, "meta_path", [_Broken()] + list(sys.meta_path))
    _Broken.calls = 0
    oqs_probe.reset()
    yield
    oqs_probe.reset()


def test_system_exit_becomes_import_error_and_is_tried_once(broken_oqs):
    for _ in range(3):
        with pytest.raises(ImportError) as e:
            oqs_probe.load_oqs()
    assert "Build Tools" in str(e.value) and "SystemExit" in str(e.value)
    assert _Broken.calls == 1                    # the slow build attempt is not repeated for every probe


def test_key_layer_reports_liboqs_unavailable_instead_of_dying(broken_oqs):
    assert signing.available() is False
    assert sender_auth.available() is False
    assert "liboqs" not in selector.available_backends()
    assert selector.available_backends()          # openssl and/or pure-python still work


def test_signing_functions_raise_a_clean_error(broken_oqs):
    from key_layer.interface import KeyLayerError
    with pytest.raises(KeyLayerError, match="not available"):
        signing.generate_signing_keys()

"""Back-end selector (Week 2 Day 1). liboqs by default; no silent fallback (Week 6, F-13).

OpenSSL (cryptography wheel) is available for ML-KEM-768/1024 but is only used when
asked for by name, because its dk is a 64-byte seed, not the FIPS 203 dk the other two use.
Every result must say which back-end made it: use `backend_banner()` in console / GUI /
Excel output. Only liboqs results are headline results (plan rule V7-1).
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from types import ModuleType

from .interface import KeyLayerError, check_level

DK_FIPS = 0   # full FIPS 203 decapsulation key (liboqs, pure-Python)
DK_SEED = 1   # 64-byte seed (OpenSSL / cryptography wheel)
DK_HYBRID_FIPS = 2   # hybrid-x25519 blob: FIPS 203 dk + 32-byte X25519 private key
DK_HYBRID_SEED = 3   # hybrid-x25519 blob: 64-byte seed + 32-byte X25519 private key (OpenSSL)

AUTO_ORDER = ("liboqs",)     # F-13: no silent fallback; OpenSSL and pure-Python only on request
ALL_NAMES = ("liboqs", "openssl", "pure-python")
_MODULES = {"liboqs": "liboqs_backend", "openssl": "openssl_backend", "pure-python": "pure_backend"}
_LEVELS = {"liboqs": (512, 768, 1024), "openssl": (768, 1024), "pure-python": (512, 768, 1024)}
_DK_FORMAT = {"liboqs": DK_FIPS, "openssl": DK_SEED, "pure-python": DK_FIPS}


@dataclass(frozen=True)
class Backend:
    name: str
    module: ModuleType
    levels: tuple
    dk_format: int

    @property
    def headline(self) -> bool:
        """Only liboqs numbers may be headline results in the report."""
        return self.name == "liboqs"

    @property
    def label(self) -> str:
        return self.name if self.headline else f"NOT the liboqs result: {self.name}"

    def keygen(self, level: int = 768):
        check_level(level)
        if level not in self.levels:
            raise KeyLayerError(f"{self.name} does not support ML-KEM-{level}")
        return self.module.keygen(level)

    def encaps(self, ek: bytes):
        return self.module.encaps(ek)

    def decaps(self, dk: bytes, ct: bytes):
        return self.module.decaps(dk, ct)


def _probe(name: str) -> Backend:
    if name not in _MODULES:
        raise KeyLayerError(f"unknown back-end {name!r}; use one of {ALL_NAMES} or 'auto'")
    mod = importlib.import_module(f"key_layer.{_MODULES[name]}")
    if name == "liboqs":
        mod._oqs()                                   # raises KeyLayerError if not importable
    if name == "openssl" and not mod.available():
        raise KeyLayerError("the cryptography wheel has no working ML-KEM")
    return Backend(name, mod, _LEVELS[name], _DK_FORMAT[name])


def available_backends() -> dict:
    """name -> Backend for every back-end that works on this machine."""
    out = {}
    for n in ALL_NAMES:
        try:
            out[n] = _probe(n)
        except Exception:
            pass
    return out


def select_backend(name: str = "auto", level: int = 768) -> Backend:
    """name: 'auto' (liboqs only), or 'liboqs' / 'openssl' / 'pure-python'."""
    check_level(level)
    if name in (None, "auto"):
        for n in AUTO_ORDER:
            try:
                b = _probe(n)
            except Exception:
                continue
            if level in b.levels:
                return b
        raise KeyLayerError("liboqs is not available; install it, or ask for another back-end with --backend")
    try:
        b = _probe(name)
    except KeyLayerError:
        raise
    except Exception as exc:
        raise KeyLayerError(f"back-end {name} is not available: {exc.__class__.__name__}") from None
    if level not in b.levels:
        raise KeyLayerError(f"{name} does not support ML-KEM-{level}")
    return b


def backend_banner(b: Backend) -> str:
    """One line for console, GUI title bar and the Excel header."""
    return f"ML-KEM back-end: {b.label}"


def active_backend_info(b: Backend) -> dict:
    """Plain dict for the Excel / JSON export (no secrets)."""
    return {"backend": b.name, "label": b.label, "headline_result": b.headline,
            "levels": list(b.levels), "dk_format": "seed" if b.dk_format == DK_SEED else "fips203"}

"""Helpers shared by the Week 2 key-layer tests."""
import pytest
from key_layer.selector import available_backends # type: ignore

AVAILABLE = available_backends()


def backend_levels():
    """(backend name, level) for every back-end that works here and every level it supports."""
    return [(n, lv) for n, b in AVAILABLE.items() for lv in b.levels]


def need(name):
    if name not in AVAILABLE:
        pytest.skip(f"{name} back-end is not available on this machine")
    return AVAILABLE[name]

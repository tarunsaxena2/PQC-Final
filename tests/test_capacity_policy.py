"""Locks the capacity definition the tool uses (see docs/capacity_decision.md and docs/week5/decisions_open.md).

Raw capacity = frames x 480 bits / 8. The shipped policy lets at most MAX_EMBED_FRACTION (50 %) of it be used.
If the team changes the definition or the fraction, this test must be changed on purpose.
"""
from pathlib import Path

import pytest

import facade_cv2 as F2
from audio_layer import audio_v2 as A2
from key_layer import sender_auth as SA

CARRIER = Path(__file__).resolve().parent.parent / "audio" / "carriers" / "music1.wav"
pytestmark = pytest.mark.skipif(not CARRIER.exists(), reason="carrier clip not present")


def test_raw_capacity_of_the_20_second_clip():
    assert F2.capacity(CARRIER) == (882000 // 1024) * 480 // 8 == 51660


def test_policy_is_fifty_percent():
    assert A2.MAX_EMBED_FRACTION == 0.5


def test_max_payload_follows_capacity_policy_and_overhead():
    cap = int(51660 * A2.MAX_EMBED_FRACTION)                              # 25,830
    assert F2.max_payload_bytes(CARRIER, 768, "pqc") == cap - 1162        # KEM ct 1088 + 74 overhead
    if SA.available():
        assert F2.max_payload_bytes(CARRIER, 768, "pqc", signed=True) == cap - 1162 - SA.signature_size()

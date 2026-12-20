import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import os
import numpy as np
from audio_ecc import (bytes_to_bits, bits_to_bytes, rs_encode, rs_decode,
                       derive_sync, find_sync)

RNG = np.random.default_rng(7)


def test_channel_with_noise_and_start_offset():
    k_hdr = b"K" * 16
    marker = derive_sync(k_hdr)
    payload = os.urandom(500)
    body = bytes_to_bits(rs_encode(payload))
    stream = np.concatenate([marker, body]).astype(np.uint8)

    # prefix of 23 junk bits simulates start trimming/misalignment
    channel = np.concatenate([RNG.integers(0, 2, 23).astype(np.uint8), stream])
    # flip 10 random bits after the marker
    for p in RNG.choice(len(body), 10, replace=False):
        channel[23 + len(marker) + p] ^= 1

    off = find_sync(lambda o: channel[o:o + len(marker)], marker, range(0, 60))
    assert off == 23
    got = channel[off + len(marker): off + len(marker) + len(body)]
    assert rs_decode(bits_to_bytes(got)) == payload

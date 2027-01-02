"""Audio layer v4 = v3 + keyed-dither QIM. Same function names as v3. v3 and v4 stego files are NOT compatible."""
import threading

from audio_layer import audio_v3 as V3
from audio_layer.audio_v3 import *  # noqa: F401,F403  (constants, errors, coded_len, check_policy)
from audio_layer.keyed_dither import keyed

_LOCK = threading.Lock()      # keyed() swaps module functions, so one call at a time


def embed_all_v3(clip, header, body, k_perm, seed, *args, **kwargs):
    with _LOCK, keyed(seed):
        return V3.embed_all_v3(clip, header, body, k_perm, seed, *args, **kwargs)


def extract_header_v3(stego, seed, header_len, *args, **kwargs):
    with _LOCK, keyed(seed):
        return V3.extract_header_v3(stego, seed, header_len, *args, **kwargs)


def extract_body_v3(stego, k_perm, seed, header_len, body_len, *args, **kwargs):
    with _LOCK, keyed(seed):
        return V3.extract_body_v3(stego, k_perm, seed, header_len, body_len, *args, **kwargs)

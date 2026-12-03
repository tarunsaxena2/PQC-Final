"""Audio-layer stub (Week 1 Day 2). Stores bytes, no real embedding."""

CAPACITY_BYTES = 51_652  # 20 s clip, same figure as the real code


class PayloadTooLargeError(ValueError):
    pass


def capacity(clip, step) -> int:
    return CAPACITY_BYTES


def embed_header(clip, header: bytes, step):
    return {"header": bytes(header), "body": None, "clip": clip}


def extract_header(stego, step) -> bytes:
    return stego["header"]


def embed_body(stego, body: bytes, k_perm: bytes, step, header_len: int):
    if len(k_perm) != 16:
        raise ValueError("k_perm must be 16 bytes")
    if header_len + len(body) > capacity(stego["clip"], step):
        raise PayloadTooLargeError("payload too large for this clip")
    stego["body"] = bytes(body)
    return stego


def extract_body(stego, k_perm: bytes, step, header_len: int, body_len: int) -> bytes:
    if stego["body"] is None:
        raise ValueError("no body embedded")
    return stego["body"][:body_len]

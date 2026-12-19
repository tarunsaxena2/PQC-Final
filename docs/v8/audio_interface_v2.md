# V8-1 Audio Interface Change (v2) - Yatharth

## Decision
Remove plaintext magic. Ciphertext travels in a separate file (--ct-file).
Header is embedded at key-derived positions and masked, so no fixed pattern.

## Key derivation (new labels, from Vaibhav's derive_keys)
- K_hdr  (16 B): seeds header position permutation
- K_perm (16 B): seeds body position permutation (unchanged role)
- K_mask (16 B): keystream to XOR-mask header bytes
Separate HKDF info labels: b"hdr-pos", b"body-perm", b"hdr-mask".

## Audio layout
Slots = all embeddable QIM slots of the clip (capacity C).
1. header_slots = first HDR_BITS (64) entries of perm(K_hdr, C)
2. body_slots   = perm(K_perm, C - HDR_BITS) over slots NOT in header_slots
Header (8 B, masked): version(1) | mode(1) | flags(1) | reserved(1) | payload_len(4)

## Function signatures
capacity(clip) -> int                      # bytes, unchanged formula
embed_header(samples, header_bytes, k_hdr, k_mask, step) -> samples
extract_header(samples, k_hdr, k_mask, step) -> header_bytes   # raises HeaderError
embed_body(samples, body_bits, k_perm, k_hdr, step) -> samples
extract_body(samples, n_bits, k_perm, k_hdr, step) -> body_bits
Input validation (V8-4): reject float and stereo audio with AudioFormatError.

## Open points to confirm with Uday / Vaibhav / Tarun
- Signature location (body, covered by tag) - Uday
- ML-DSA parameter set, signature size - Vaibhav
- ct.bin file name/format and --ct-file flag - Tarun
- Sync marker (V8-6) derived from K_hdr, not a fixed pattern

## Failure behaviour
Wrong key -> header version/mode invalid -> HeaderError (clean, no output).

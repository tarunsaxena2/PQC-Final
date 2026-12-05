
## Change log
- Week 2 Day 2: extract_header(stego, n_bytes, step) now takes n_bytes. The receiver first reads a fixed-size prefix
  (for example 8 bytes), decodes level and mode, then reads the full header. Header positions are sequential, so a prefix read is valid.
- embed_body skips header positions: body positions = keyed permutation filtered to positions >= 8 * header_len.
- Audio layer adds no length prefix; body_len comes from the header. Body capacity = capacity(clip) - header_len.
- dither_seed is a per-call argument (no shared module-level RNG).

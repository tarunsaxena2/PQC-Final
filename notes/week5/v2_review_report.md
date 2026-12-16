# Independent review of container v2 (reviewer: Uday). Status values: pass / fail / fix.

| # | Item | Where to check | Evidence | Status | Fix and owner |
|---|---|---|---|---|---|
| 1 | No magic in the embedded bytes | tests: test_embedded_bytes_contain_no_v1_magic, E11 | | | |
| 2 | Mode byte placement (inside the encrypted block, not a fixed fingerprint) | spec section 2; open_sealed | | | |
| 3 | Length-field bounds (sealed_len, sig_len, payload_len checked before use) | read_blob, open_sealed; T19 | | | |
| 4 | Signature checked before the data is trusted (payload not released before verify) | finalize; facade call order | | | |
| 5 | Constant-time comparisons (tag by GCM; signature by the library; no == on secrets) | grep the facade and key layer | | | |
| 6 | Nonce uniqueness, fresh KEM encapsulation and fresh key per message | test_nonces_do_not_repeat; Vaibhav's D3 checks | | | |
| 7 | Authenticated-data coverage (key blob, level, mode, flags, signature, payload) | T18 | | | |
| 8 | Error messages do not leak (one generic message; separate signature message only after the tag passed) | test_generic_failures_share_one_message | | | |
| 9 | Version handling (version 2 only; v1 not mixed in) | open_sealed; facade format selection (D-6) | | | |
| 10 | No secrets in logs, JSON, Excel, exceptions | grep (commands below) | | | |
| 11 | Randomness sources (os.urandom only for nonce and slot filler) | test_source_scan | | | |
| 12 | Key buffers: best effort only (bytes copies cannot be wiped) | state in 6.12c | | | |
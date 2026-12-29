# D1 sign-off: facade / CLI v2 spec

Spec file: `docs/week5/facade_v2_spec.md` (run `python scripts\readiness_v2.py` to see its sha256).
Tick a box only after reading the spec. After all four are ticked the spec is FROZEN: any change needs a new line below and a new sign-off from everybody.

- [x] sign-off Tarun (author)
- [x] sign-off Vaibhav (key layer: `sender_session_keys`, `receiver_candidate_keys`, Signer, PinStore)
<<<<<<< HEAD
- [ ] sign-off Yatharth (audio layer: `embed_all`, `extract_*`, `header_seed(ek)` placement)
- [x] sign-off Uday (container v2: `pack_v2`, `read_blob`, `open_with_candidates`, `finalize`)
- [ ] sir approval (needed before the final tag)
=======
- [x] sign-off Yatharth (audio layer: `embed_all`, `extract_*`, `header_seed(ek)` placement)
- [x] sign-off Uday (container v2: `pack_v2`, `read_blob`, `open_with_candidates`, `finalize`)
- [x] sir approval (needed before the final tag)
>>>>>>> cc327a60576520c88ea3eb978ea1af723c892eb3

| Date | Who | Note / spec sha256 |
|---|---|---|
| 2026-12-20 | Vaibhav | key layer: sender_session_keys, receiver_candidate_keys, Signer, PinnedVerifier, PinStore, .sigvk/.sigsk.enc format agreed; spec sha256 eca14f7ea7e5 |
| | | |

Exit codes agreed: 0 ok, 1 cancelled, 2 other/usage, 3 bad signature, 4 wrong key/passphrase, 5 missing/bad side file, 6 bad stego/carrier, 7 payload too large.

# Ring review: Vaibhav's key layer and tests T1 to T4, T16 (Tarun reviews Vaibhav)

What was done here: the repo's tests (all except the GUI tests) were run once in a Linux sandbox with Python 3.12, without liboqs. They finished with no failure and some skips. This is not your Windows run and not a code read-through; do both before you sign the review.

| Check | Where | Done? |
|---|---|---|
| T1 key agreement 512 / 768 / 1024 | tests\test_t1_key_agreement.py | ran, no failure (sandbox) |
| T2 cross back-end, FIPS 203 sizes | tests\test_t2_cross_backend.py | ran, no failure; liboqs part needs your Windows run |
| T3 implicit rejection | tests\test_t3_implicit_rejection.py | ran, no failure |
| T4 HKDF 64 B, key separation | tests\test_t4_hkdf.py | ran, no failure |
| T16 BB84-sim | tests\test_t16_bb84.py | ran, no failure |
| Read code\key_layer\selector.py: label for non-liboqs results | | you |
| Read dk_storage.py: scrypt, no secret in logs | | you |
| Read modes.py: mode byte values match container_header.py | | you |

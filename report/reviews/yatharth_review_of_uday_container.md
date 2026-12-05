# Ring review: Uday's container layer (reviewer: Yatharth Raghuvanshi)
Date: 2026-12-05 | Commit reviewed: ffd4ce8 yatharth

## Summary
- code/container.py: pack, unpack and body_length are still the Week 1 stub (the file docstring says "Real pack/unpack come in Week 2"). They pass bytes through; there is no encryption, IV, padding or MAC yet.
- Reviewable today: header_encode and header_decode. These work.
- Tests T5, T6 and T11 are not present in the repo at this commit (tests/ holds only test_container_stub.py). T14 is partly covered by test_header_round_trip.
- Overall: approve header; re-review pack/unpack when the real code is merged.

## Evidence
- results/week2/yatharth/review_edge_cases.txt (probe: round trips OK; 8 tamper/wrong-key/truncation cases accepted because the stub does no MAC)
- results/week2/yatharth/review_unknown_mode.txt

## Findings
| # | Where | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | pack/unpack/body_length | info | Still the stub; tamper, wrong key, wrong header and truncation are all accepted. Not a bug yet; T6 and T11 cannot be run. | Push the real encrypt-then-MAC code and T5, T6, T11. |
| 2 | pack returns np.ndarray of bits; my audio embed_body takes bytes | medium | Passing the bit array to embed_body would silently give wrong data. | Adapter: send np.packbits(bits).tobytes(); receive np.unpackbits(np.frombuffer(b, np.uint8)). Agree who owns it (facade, Tarun). |
| 3 | Header.body_len | medium | Field comment says "bytes in IV + ciphertext + tag", but test_stub_pass_through sets it to the plaintext length. The audio layer needs the body byte count. | Confirm meaning; use body_length(n, gcm) to convert. |
| 4 | header_decode mode byte | low | Unknown mode values (low nibble above 2): accepted (low severity) | Reject mode > 2 with ContainerError. |
| 5 | header_decode body_len | low | body_len is not checked against anything at decode time. | Check it against the embedded capacity at extract time. |
| 6 | Header authentication | design | The header is plain; it is safe only if the real pack puts header + IV + ciphertext inside the MAC (plan: encrypt-then-MAC). | Verify when real code lands. |

## Checklist results
- MAC checked before decryption: not checkable (stub)
- compare_digest used: not checkable (stub)
- MAC covers header + IV + ciphertext: not checkable (stub)
- No partial plaintext on failure: not checkable (stub)
- No secrets in logs or messages: header code reviewed, nothing logged; pack/unpack not checkable
- Empty payload round trip: OK (stub); real behaviour unchecked (needs one 16 B padding block)
- Wrong ciphertext in header: not checkable (stub)
- Missing QKD key file (hybrid-qkdsim): not in container.py; belongs to the key layer / T11
- Unknown mode byte: accepted (low severity)
- Truncated header: rejected cleanly (ContainerError "header truncated")
- Bad magic, bad version, unknown level, empty header: rejected cleanly
- T6 flips each of header, IV, ciphertext, MAC: test not present

## Answers I need from Uday
- Does Header.body_len mean IV + ciphertext + tag bytes?
- Fixed header size is 11 B (4 magic + 1 version + 1 level + 1 mode + 4 body_len), plus the KEM ciphertext. Confirm.
- Who converts bits and bytes between pack and embed_body?

## What I could not check
MAC order, compare_digest, tamper and wrong-key rejection, no-partial-output, GCM path, AES-CBC padding, zeroising. Re-review after the real pack/unpack is merged; rerun scripts/review_container_edge_cases.py.

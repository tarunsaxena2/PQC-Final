# Implementation-security checklist (container layer)

- [ ] MAC verified before any decryption (test: test_mac_checked_before_decrypt)
- [ ] MAC compared with hmac.compare_digest (code\container_crypto.py)
- [ ] MAC covers header + IV + ciphertext (T6: every header and body bit flip rejected)
- [ ] One uniform error message for wrong key, tamper, bad length (T11)
- [ ] No partial output: unpack returns the whole file or raises
- [ ] No secrets in logs, Excel or JSON (scan the final code, then tick)
- [ ] Fresh random IV or nonce per message (see randomness_audit.md)
- [ ] Key buffers wiped on a best-effort basis; limit stated (immutable bytes copies cannot be wiped)

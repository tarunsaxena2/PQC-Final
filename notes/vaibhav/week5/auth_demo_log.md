# Sender-authentication demo log (Week 5, V8-2)

ML-KEM back-end: liboqs

| Step | Result |
|---|---|
| Receiver tries to pin Alice's key with a wrong fingerprint | refused: fingerprint does not match the key file; nothing was pinned |
| Receiver pins Alice's key after comparing the fingerprint over a trusted channel | pinned, fingerprint cfb5-aaa0-dbbb-c404-7670-1cbb-2994-6217 |
| Alice signs the container header + nonce + receiver key hash | ML-DSA-65, signature 3309 B, signed message 1213 B |
| Receiver verifies the genuine file against the pinned key | accepted |
| One bit of the header (mode / level area) is changed | rejected: sender signature is not valid |
| One bit of the nonce is changed | rejected: sender signature is not valid |
| The file is passed off as made for another receiver | rejected: sender signature is not valid |
| One bit of the signature is changed | rejected: sender signature is not valid |
| Mallory signs the same header with her own key | rejected: sender signature is not valid |
| Mallory hands over her verification key file as 'Alice's' | rejected: sender key does not match the pinned key |
| Signature checked under a name that was never pinned | rejected: no pinned key for this sender name |

Mallory's verification-key fingerprint: 946f-91e1-981a-11e5-1cc4-efa9-dc25-cd1d

Expected: only the genuine file is accepted; every changed, forged or unpinned case is rejected.
The fingerprint comparison over a trusted channel is what stops an attacker who replaces both the key and the file.

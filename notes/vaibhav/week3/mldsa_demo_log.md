# ML-DSA demo log (Week 3 Day 3)

ML-KEM back-end: liboqs

| Step | Result |
|---|---|
| Receiver signs its ML-KEM-768 public key with ML-DSA-65 | verification key 1952 B, signature 3309 B |
| Sender verifies the genuine ek with the receiver's verification key | True |
| Attacker swaps in his own ek, keeps the receiver's signature | False |
| Attacker signs his own ek with his own key; sender still trusts the receiver's key | False |
| Same forgery checked with the attacker's key (shows why the fingerprint must be compared) | True |
| Genuine signature checked for ML-KEM-1024 (level is bound into the message) | False |

Receiver verification-key fingerprint: e8d9-72ea-8468-24e9-b6c6-86c7-66f5-3db2
Attacker verification-key fingerprint: 45f2-7f47-b921-848f-113b-9cc1-5b1e-6685

Expected: step 2 True; steps 3, 4 and 6 False; step 5 True. The sender must get the receiver's
fingerprint over a trusted channel; otherwise an attacker can substitute both keys.

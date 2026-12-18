# Message to sir (copy, fill the [ ])

Subject: Week 5 (v8 security hardening) - request for approval

Respected Sir,

We finished the v7 submission earlier (tag `audio-layer-final` and the submitted version are untouched). Now we want to do the Week 5 hardening on branch `main`, as a separate final tag `v2-hardening-final`:

1. Container v2: no plaintext magic, AES-256-GCM, key blob masked.
2. Sender authentication with ML-DSA-65 and a pinned verifier key.
3. Signature verified before the payload is released.
4. Timing and benchmark rerun in a booked window, results stored in `final_results_v2.xlsx`; old claims are flagged pre-v2.
5. Limitations written down (14 points), for example: the signature does not detect small audio noise because QIM tolerates it.

Status today: [Uday container v2 merged / Vaibhav key layer v2 pushed / Tarun CLI + docs done / Yatharth audio part pending].
Please confirm that we may proceed and freeze after your approval.

Thank you,
Tarun Saxena (on behalf of the team)

# QKD note, part D: time to deploy and practical problems (Tarun)

STATUS: DRAFT. Source opened by Claude on 2026-12-03. Before you cite it, open the source yourself and write your own access date.

Source [P]: ANSSI, BSI, NLNCSA and the Swedish NCSA (Swedish Armed Forces), "Position Paper on Quantum Key Distribution", January 2024.
URL used: https://www.forsvarsmakten.se/contentassets/f7199ed1b90f41529b76970bdb5fce1c/position-paper-on-quantum-key-distribution.pdf
(ANSSI landing page: https://cyber.gouv.fr/en/publications/jointly-led-international-publications/position-paper-on-quantum-key-distribution/)
Access date: 2026-12-03 (replace with yours: ____-__-__)

## Text (about 200 words)

Deploying QKD is a hardware project, not a software update. The four agencies state that QKD cannot run on ordinary computing hardware and needs single-photon sources and detectors, and that buying and then maintaining a system over its whole life is very costly [P, p. 3]. They add that such equipment cannot reach every user or mobile devices [P, p. 3]. A new security burden also appears: because QKD detects eavesdropping, any interference with the channel turns into denial of service, and the cost of protecting quantum channels is still unknown [P, p. 3].

Before the first key can be made, both ends need classical authentication, either a pre-shared secret key that must be distributed and renewed, or a post-quantum signature scheme with a key infrastructure [P, p. 4]. Confidence in the technology is also not yet in place: the paper says no QKD protocol has gone through a standardisation process, no complete security proof exists for a practically relevant protocol, and evaluation methods for physical attacks on devices still have to be developed [P, pp. 4-5]. Post-quantum cryptography, in contrast, can be deployed on classical hardware and in existing communication infrastructure [P, p. 5]. The agencies conclude that QKD currently suits only niche use cases [P, p. 5].

## Open items (not in this text yet)
1. **Sourced deployment time.** The paper gives no time figure for rolling out a QKD link. Only add a number if you open a source that states one (for example EuroQCI project documents, which the paper names). Do not estimate.
2. Parts B (distance and key rate) and C (quantum cloud) cover distance limits and trusted nodes, so they are mentioned only through [P] here, not repeated.
3. Leads found by search but NOT opened, so do not cite them yet: NSA page "Quantum Key Distribution (QKD) and Quantum Cryptography (QC)"; UK NCSC "Quantum security technologies" white paper. Both are listed in the reference list of [P].

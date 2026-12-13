# QKD note (merged A to D): paste B and C when they arrive, then delete the TODO lines

STATUS: Part A (Vaibhav) and part D (Tarun) are in. Part B (Yatharth) is still an empty template in the repo and part C (Uday) was not found. Nothing is invented for B and C: the markers below stay until the owners send sourced text. Access dates below are the ones in the parts; replace part D's date with your own after opening the source yourself.

**What QKD is.** Quantum key distribution uses quantum states sent over a physical channel to agree a key; eavesdropping disturbs the states and can be detected. This project's BB84 is a classical simulation used only for comparison, not a claim of quantum security.

**A. Hardware and cost (access 25 Nov 2026).** NSA guidance says QKD needs special-purpose equipment because its security comes from the physical layer, and lists higher infrastructure cost among its limitations (read through a secondary summary; open the NSA page and confirm the current wording first, it may have been rewritten in June 2026). UK NCSC states that quantum-safe algorithms run on today's classical computers and need no specialist hardware, that combining QKD hardware with existing networks adds complexity, and that QKD gives no authentication. A vendor article argues equipment costs are falling; cite it as an opinion only.

**B. Distance and key rate.** [TODO Yatharth: sourced text and fact table; no figures from memory.]

**C. Quantum-cloud access (IBM Quantum).** [TODO Uday: access model, queueing, qubit limits, why it is not a way to run key exchange.]

**D. Time to deploy and practical problems (access 3 Dec 2026, replace with yours).** The joint position paper of ANSSI, BSI, NLNCSA and the Swedish NCSA (Jan 2024) states that QKD needs single-photon sources and detectors, that buying and maintaining a system is costly, that it cannot reach every user, and that interference with the channel becomes denial of service. Both ends still need classical authentication (a pre-shared key or a post-quantum signature). It says no QKD protocol has been standardised and no complete security proof exists for a practically relevant protocol, and concludes that QKD suits niche use cases while PQC can use classical hardware. The paper gives no deployment-time figure; none is stated here.

**What it means for this project.** ML-KEM needs no quantum hardware and works on any network path. It puts more bytes on the wire than the BB84 classical channel (2,272 B against 648 B in E1); the argument for it is deployment, not size.

Placement (Week 3 Day 4): sourced paragraphs in 1.2 and 2.1; replace the "qualitative argument" bullet in 6.11.

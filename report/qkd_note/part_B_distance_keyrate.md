QKD Note, Part B: Distance Limits and Key Rate

Author: Yatharth Raghuvanshi
Status: DRAFT

Text
Why fibre loss limits distance and why quantum signals cannot be amplified like classical ones (no-cloning).

Optical fibre limits QKD distance because photons are progressively lost through absorption and scattering as they travel. This reduces the probability of successful photon detection over longer distances. Unlike classical optical signals, quantum signals cannot simply be measured, copied and amplified to restore their strength. The no-cloning theorem prohibits the perfect copying of an unknown quantum state. Therefore, conventional optical amplification cannot be used to extend QKD links in the same way as classical communication systems. [1]

How secret key rate falls with distance. Reported distances and rates.

The secret key rate (SKR) generally decreases as transmission distance increases. A fibre-based twin-field QKD experiment demonstrated transmission over 1,002 km, with an asymptotic secure key rate of 9.53 × 10⁻¹² bits per pulse. A satellite-based QKD experiment demonstrated communication over 1,120 km, achieving a finite secret key rate of 0.12 bits per second. These are experimental demonstrations, not commercial service guarantees. [2, 3]

Trusted-node relays and their security cost; satellite links as another route.

Trusted-node relays extend QKD networks by using intermediate stations to receive and forward key material. However, these intermediate nodes must be trusted because a compromised node could expose the keys passing through it. Satellite-based QKD offers another approach by transmitting quantum signals through free space, potentially connecting distant ground stations without requiring extremely long terrestrial fibre links. [3, 4]

Contrast with ML-KEM.

ML-KEM (Module-Lattice-Based Key-Encapsulation Mechanism) operates over ordinary public communication networks. Its key exchange does not require quantum channels, photons or specialised optical infrastructure. Therefore, it has no inherent geographical distance limit and can be deployed as software over conventional network connections. Its security is computational, based on the difficulty of the Module Learning with Errors problem, rather than quantum-mechanical principles. A simulation of QKD must never be described as demonstrating quantum security. [5]

Fact Table (For Tarun's Merge Check)
Claim	Figure	Type (measured/commercial/theory)	Medium	Source	Access date
Twin-field QKD transmission distance	1,002 km	Measured experiment	Fibre	[2]	13 December 2026
Asymptotic secure key rate	9.53 × 10⁻¹² bits/pulse	Theory (based on experiment)	Fibre	[2]	13 December 2026
Finite-size secure key rate	8.75 × 10⁻¹² bits/pulse at 952 km	Experimental analysis	Fibre	[2]	13 December 2026
Entanglement-based QKD transmission distance	1,120 km	Measured experiment	Satellite/free-space	[3]	13 December 2026
Satellite QKD secret key rate	0.12 bits/second	Measured experiment	Satellite/free-space	[3]	13 December 2026
References

[1] Stanford Encyclopedia of Philosophy, Quantum Entanglement and Information.
https://plato.stanford.edu/archives/spr2024/entries/qt-entangle/

[2] Liu et al., Experimental Twin-Field Quantum Key Distribution over 1000 km Fiber Distance, Physical Review Letters, 2023.
https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.130.210801

[3] Yin et al., Entanglement-based secure quantum cryptography over 1,120 kilometres, Nature, 2020.
https://pubmed.ncbi.nlm.nih.gov/32541968/

[4] ITU-T Recommendation X.1713, Security requirements for the protection of quantum key distribution nodes, 2024.
https://www.itu.int/rec/dologin_pub.asp?id=T-REC-X.1713-202404-I%21%21PDF-E&lang=e&type=items

[5] NIST, FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard, 13 August 2024.
https://www.nist.gov/publications/module-lattice-based-key-encapsulation-mechanism-standard

Note: Verify the numerical results against the original publications and enter the actual date you accessed each source before submission.
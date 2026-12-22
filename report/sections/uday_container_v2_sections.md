# 4.4 Container v2: encryption, integrity and sender authentication (Uday)

Container v2 replaces the fixed, recognisable header of container v1 by two byte strings. The only plaintext field is the security level, which the receiver knows from its own key file.

Key blob. The key blob has CT(L) + 36 bytes (1,124 bytes at ML-KEM-768): the KEM ciphertext, a 32-byte slot and a 4-byte length of the sealed block. The slot holds the sender's X25519 public key in the hybrid-x25519 mode and random bytes in the other modes, so the blob has the same length in every mode. Before embedding, the blob is XORed with mask = SHAKE-256("PQCS2-blob-mask" || ek), where ek is the receiver's public key. The mask removes fixed patterns (the leading zero bytes of the length field and the cleared top bit of an X25519 key). It is derived from public data, so it gives no secrecy against someone who knows ek.

Sealed block. The hidden file P is placed in the plaintext
    Q = version || mode || flags || 0x00 || sig_len || signature || payload_len || P        (4.x)
and encrypted with AES-256-GCM:
    (C, T) = AES-256-GCM(K_AES, N, Q, AAD),  AAD = "PQCS2" || L || B                       (4.y)
where N is a fresh 96-bit random nonce, L is the security level and B = kem_ct || slot || sealed_len is the key blob before masking. The sealed block is N || C || T and has 38 + sig_len + |P| bytes. The mode, the flags, the signature and the lengths are part of Q, so they are encrypted and authenticated. The key blob and the level are covered by the tag as associated data.

Sender authentication. If the sender signs, the signature is sigma = ML-DSA.Sign(sk, M) with
    M = "PQCS2-sig" || L || mode || kem_ct || slot || |P| || SHA3-256(P) || SHA3-256(ek)    (4.z)
The hash of ek binds the message to one receiver, so a receiver cannot re-send it to a third party as if it had been addressed to them. The signature is inside the encrypted block, so it can be checked only after the tag has been verified.

Receiving. The receiver (1) unmasks the key blob and rejects a length outside the capacity of the audio, (2) obtains one key pair per candidate mode from the key layer, (3) decrypts the sealed block and verifies the tag for each candidate until one succeeds, (4) parses the plaintext with bounds checks, (5) verifies the signature against the pinned sender key when verification is requested, and (6) writes the file only after all checks have passed. Wrong key, damaged data and a block that is not a container give one generic error. A signature failure gives a separate error, which can occur only after the tag has verified.

Overhead. The container adds CT(L) + 74 + sig_len bytes to the payload before error-correction parity: 1,162 bytes without a signature at ML-KEM-768, and 4,471 bytes with an ML-DSA-65 signature of 3,309 bytes. The percentage of a clip's capacity is computed from the capacity in Table 4.2. Parity is added outside the container.

Limits. The mask and the position of the key blob depend on the receiver's public key, so they hide the pattern only from someone who does not know that key. The ciphertext and the X25519 key are assumed, not proven, to look random after masking. The amount of embedded data is not padded.

# 3.3 Data flow diagram, level 0 (container v2)
Entities: Sender, Receiver, Key layer, Audio layer. One process: Container v2. Data stores: receiver public key file (ek), sender signing key file, pinned sender store.
Flows in: payload file, ek, K_AES (32 B) and K_perm (16 B) from the key layer, signature from the signer. Flows out: key blob and sealed block to the audio layer (hide); payload file and the verified flag to the Receiver (extract).

# 3.4 Data flow diagram, level 1 (container v2)
Hide: P1 build the key blob (kem_ct, slot, length) -> P2 build the plaintext Q -> P3 sign (optional) -> P4 encrypt with K_AES and compute the tag (AAD = L and the key blob) -> P5 mask the key blob with a mask derived from ek -> to the audio layer.
Extract: R1 unmask the key blob and check the length -> R2 candidate keys from the key layer -> R3 decrypt and verify the tag per candidate -> R4 parse with bounds checks -> R5 verify the signature against the pinned key -> R6 release the file. Failure of R1 to R4 gives one generic error and no output.
Label on the figure: ek (mask and fingerprint), K_AES, K_perm, the signature flow, and the pinned key store.
# 6.12d Deployment limits and overhead (Tarun)

**Overhead.** Container v1 adds a fixed header of 1,099 B (magic, version, level, mode byte, ML-KEM-768 ciphertext of 1,088 B, payload length) and, in the body, a 16 B IV, up to 16 B of padding and a 32 B HMAC-SHA256 tag. For a 1 KiB payload that is 1,163 B in total, or 2.25% of the 51,660 B capacity of a 20 s clip (E8, sheet E8_Container). In E2 a 1 KiB payload uses 4.2% of capacity with ML-KEM-768 and a 32 KiB payload 65.7%. Only the ciphertext is embedded; the receiver's 1,184 B public key is shared in advance, so the PQC key exchange is 2,272 B in total.

**Where the limits are.**
- Windows only: all results come from one Windows 11 laptop with Python 3.14.5. No Linux, no embedded device and no second machine was tested.
- Headline numbers come from liboqs 0.16.0. The pure-Python ML-KEM is for validation only and is not constant-time. OpenSSL rows are not headline.
- The liboqs rows create a new liboqs context per call, so liboqs against OpenSSL is not a pure library comparison.
- The header has a fixed plaintext magic value, so a stego file can be recognised as one (see 6.12b).
- Embedding is fragile: MP3, resampling and trimming break it (see 6.9).
- Key exchange alone does not authenticate the receiver; the ML-DSA demo signs the public key (see 6.12a).
- Wiping keys from memory is best effort in Python (see 6.12c).
- BB84 is a classical simulation. hybrid-qkdsim reads K_QKD from a simulated key file. Nothing here is quantum security.
- Memory: tracemalloc sees only the Python heap. The process-level peak (psutil peak_wset) and the idle baseline show native liboqs memory.

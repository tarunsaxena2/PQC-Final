# Reading notes: existing AES-CBC / HMAC code (pqc_stego_benchmark.py, Tarun's branch)

Answer each from the code, with the line number:
1. Is there a MAC at all? Is it checked before decryption?
2. What does the MAC cover (header, IV, ciphertext)?
3. Is the comparison constant-time (hmac.compare_digest)?
4. Is the IV fresh per message? (line 658 uses os.urandom(16))
5. Is padding correct for 0, 1, 15, 16 and 17 bytes?
6. Are the encryption and MAC keys separate?
7. Does the facade call this code or code\container.py?

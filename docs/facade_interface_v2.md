# Facade interface v2 (after Vaibhav's key-layer reply)

## Functions
| Function | Change from v1 |
|---|---|
| keygen(level, out_dir, passphrase, backend="auto") | passphrase (at least 8 characters) and backend added |
| hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto") | backend added. No passphrase: hide only uses the public key |
| extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto") | passphrase and backend added |
| capacity(carrier) | unchanged |
| backend_banner(backend), active_backend_info(backend) | new: text and dict for console, GUI and the Excel header. Only liboqs is a headline result |
| header_level(level), normalize_backend(name), check_passphrase(p), zeroise_all(*buffers) | new helpers |
New errors: WeakPassphraseError, WrongPassphraseError (next to KeyMismatchError, PayloadTooLargeError, MissingQkdKeyFileError, BadStegoFileError).

## Decisions made in this update
- Level conversion 512 / 768 / 1024 to header 1 / 2 / 3 lives only in header_level() (LEVEL_TO_HEADER). Nothing else converts.
- The passphrase is never a command-line argument. The CLI asks with a hidden prompt (twice for keygen). PQC_STEGO_PASSPHRASE is only for scripts and tests. The GUI uses masked fields.
- extract() wipes the shared secret (a bytearray) with zeroise_all() in a finally block, so it is wiped on errors too.
- Back-end names follow the key layer: auto, liboqs, openssl, pure-python. The benchmark script flag is "pure"; the facade accepts both.
- The CLI checks that the stego and key files exist before it asks for the passphrase. Ctrl+C or no input cancels cleanly (exit 1, no traceback).

## Still open
- hybrid-x25519 ciphertext is 1120 B (1088 + 32). Uday's header takes 1088. Option A: header +32 B, header length decided by the mode byte (my vote, 0.06% of the 51,652 B capacity, one stego file, extract signature unchanged). Option B: X25519 key in a separate file (extra file, extract needs one more argument). The mock does not implement either.
- Optional qkd_key_file and out arguments need agreement of all four members.
- The real facade is not written. facade_real_template.py has the call order with Vaibhav's function names. Check the names and the return values against his note first.
- Not verified: Vaibhav's code. The names and return values come from his message only.

## What the mock does NOT do
No real crypto: the passphrase check is a hash, the "stego file" is a byte container and not audio, there is no MAC (so the flipped-bit check is SKIP), no scrypt, no liboqs.

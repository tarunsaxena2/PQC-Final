# Week 2 Day 4: safe dk storage and zeroising

## dk storage (Windows)
- Default and always on: scrypt (n = 2^15, r = 8, p = 1, 16-byte random salt) derives an AES-256-GCM key from the passphrase; the whole header is authenticated. Passphrase minimum 8 characters, never stored or printed.
- Wrong passphrase and a damaged file give the same plain message ("wrong passphrase or damaged key file"), so the error leaks nothing.
- Optional hardening: `--restrict-acl` runs `icacls` to remove inherited rights and leave the current user read-only. It never raises; it reports whether it worked. DPAPI is not implemented (the plan says icacls or DPAPI).
- Nothing relies on Unix file mode bits.
- Files: `receiver.ek` (public), `receiver.dk.enc` (secret). Never commit `*.dk.enc`, `keys/` or `sim_qkd.key`; the pack adds them to `.gitignore`.

## Zeroising (best effort)
`zeroise` and `zeroise_all` overwrite bytearrays and writable memoryviews. `read_dk_encrypted` and `decapsulate_from_file` return bytearrays so the caller can wipe them. Python `bytes` are immutable and the interpreter may keep copies, so this is NOT a guarantee. The report (6.12c) and the limitations note must say "best effort", never "memory is wiped".
The `keygen` tool wipes the dk buffer after writing the file.

## Integration day
Tarun replaces the stub with these modules; fix only issues inside the key layer. Check: `python code\key_layer_cli.py selftest`.

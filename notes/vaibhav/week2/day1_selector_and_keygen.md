# Week 2 Day 1: back-end selector, --backend flag, keygen tool

Code: `code/key_layer/selector.py`, `code/key_layer/keygen_tool.py`, `code/key_layer/dk_storage.py`, `code/key_layer_cli.py`.

## Rules implemented
- `select_backend("auto", level)` tries liboqs, then pure-Python. OpenSSL (cryptography wheel) is used only when asked for by name, because its dk is a 64-byte seed and it has no ML-KEM-512.
- Every back-end carries a label. Anything that is not liboqs is labelled `NOT the liboqs result: <name>`; only liboqs results may be headline numbers (plan V7-1).
- `backend_banner(b)` gives one line for the console, GUI and Excel header. `active_backend_info(b)` gives a plain dict (no secrets) for the Excel and JSON export. Tarun calls these from the GUI and exporter.
- The keygen tool writes `receiver.ek` (public) and `receiver.dk.enc` (secret, always passphrase-encrypted). Binary mode, pathlib. It refuses to overwrite existing files unless told to.

## Commands (cmd, venv active, project root)
```
python code\key_layer_cli.py backends
python code\key_layer_cli.py keygen --level 768 --backend auto --out keys
python code\key_layer_cli.py selftest
```
For a non-interactive run: `set PQC_PASSPHRASE=your long passphrase` then add `--passphrase-env PQC_PASSPHRASE`.
For Tarun's `--backend` flag: pass the value to `select_backend(value, level)`; valid values are `auto`, `liboqs`, `openssl`, `pure-python`.

## For the other layers
`generate_receiver_keys(level, out_dir, passphrase, backend)`, `encapsulate_to_file_key(ek_path, backend)` and `decapsulate_from_file(dk_path, ct, passphrase, backend)` are the calls the hide / extract facade needs. `decapsulate_from_file` returns the secret as a bytearray that the caller must zeroise.

# Facade and CLI v2 spec (Week 5, D1) - Tarun

Status: DRAFT for sign-off by Vaibhav, Yatharth, Uday, Tarun. After all four sign, the spec is frozen (no flag or exit code changes).
Code: `code/facade_v2.py` (real), `code/facade_v2_mock.py` (mock), `code/tool_cli_v2.py` (CLI). Old `facade_real.py` / `tool_cli_real.py` are not changed.

## Commands
Run as `python code\tool_cli_v2.py [--mock] <command> ...`

| Command | Arguments (default) | What it does |
|---|---|---|
| backends | - | list liboqs / openssl / pure-python |
| keygen | `--level` 512/768/1024 (768), `--out` (keys), `--backend` (auto), `--hybrid` | receiver ML-KEM key pair; passphrase prompt |
| **sign-keygen** | `--out` (keys) | sender ML-DSA-65 key pair: `sender_sign.vk` public, `sender_sign.sk` encrypted |
| hide | `--carrier` `--file` `--ek` (required), `--level` (768), `--mode` pqc/hybrid-x25519/hybrid-qkdsim (pqc), `--qkd-key-file`, `--out`, `--backend`, `--gcm`, **`--ct-file`**, **`--sign SENDER.sk`**, **`--sig-out`** | embed |
| extract | `--stego` `--dk` (required), `--qkd-key-file`, `--out`, `--backend`, **`--ct-file`**, **`--verify SENDER.vk`**, **`--sig-file`** | extract |
| capacity | `--carrier`, `--level` (768) | largest payload per mode |
| qkd-keyfile | `--out` (sim_qkd.key) | simulated QKD key file (a simulation) |
| selftest | - | tiny v2 round trip (ct-file + sign + verify + 2 error cases) |

Global: `--mock` runs on the mock facade (no cryptography, prints a warning). Passphrases: hidden prompt, or env
`PQC_STEGO_PASSPHRASE` (receiver key) / `PQC_STEGO_SIGN_PASSPHRASE` (signing key); never on the command line.

## Flag -> layer function
| Flag | Layer function |
|---|---|
| `--ct-file` (hide) | key layer `encapsulate_to_file_key` -> ct goes to `write_ct_file`; container header gets a same-length random placeholder (`header_encode(replace(header, kem_ct=...))`); MAC/tag still use the real header |
| `--ct-file` (extract) | `read_ct_file` -> `dataclasses.replace(header, kem_ct=...)` before `decapsulate_from_file` |
| `--sign` | `key_layer.signing` ML-DSA-65 over `SIG_DOMAIN + SHA-256(real header + body)`; signing key opened by `sign_keys_v2.read_sk` |
| `--verify` | same message rebuilt from the extracted body; `Signature.verify` BEFORE `unpack_bytes`; no output file on failure |
| `--sig-out` / `--sig-file` | signature side file `PQSG` + version + signature (default `<stego>.sig`) |

## Exit codes and messages
| Code | Meaning | Message (no secret in any message) |
|---|---|---|
| 0 | ok | - |
| 1 | cancelled (Ctrl+C / EOF at prompt) | `Cancelled.` |
| 2 | other error / missing input file / usage | `Error: <what> not found: <path>` |
| 3 | **bad signature** | `the sender signature is NOT valid for this stego file (wrong sender key, changed file, or missing --ct-file)` |
| 4 | **wrong key / passphrase / authentication** (also: missing `--ct-file` when one was used, wrong signing passphrase) | `wrong key, wrong QKD key file, or damaged stego file (authentication failed). If the file was hidden with --ct-file, pass the same --ct-file.` / `Wrong passphrase, or the secret key file is damaged.` |
| 5 | **missing or bad side file**: `--ct-file` path not found or wrong file, signature file missing/damaged format, QKD key file | `--ct-file not found: <path>` / `signature file not found: <path>` |
| 6 | **bad stego file, carrier, unsupported audio** (not 16-bit mono PCM WAV) | `carrier must be a 16-bit mono PCM WAV file` |
| 7 | payload too large | `payload too large: N B file needs M B (...), carrier holds K B` |

Why a missing `--ct-file` is code 4, not 5: when the embedded header only holds a placeholder, a wrong/missing ciphertext is
indistinguishable from a wrong key by design (no oracle). The `--ct-file` hint is added to the message. A ct-file path
that does not exist at all is code 5.

## What is real and what is a stand-in (until teammates deliver)
- `--ct-file`: the real ciphertext is NOT in the audio. Audio capacity does NOT grow yet: the header keeps a placeholder of
  the same size. The real saving needs Uday's container v2 (header without ciphertext).
- `--sign` / `--verify`: signature is a side file (`.sig`) over the embedded bytes. The signature does not cover small audio
  noise (QIM tolerates it). A signature field inside the container needs Uday's container v2.
- If Vaibhav's key-file format for signing keys differs from `sign_keys_v2.py`, only that module changes.

## Sign-off
| Member | Layer | Signed (date) |
|---|---|---|
| Vaibhav | key layer | |
| Yatharth | audio layer | |
| Uday | container | |
| Tarun | tool | |

## Addendum 16 Dec: container v2 + key layer v2 (needs sign-off)
`--container v2` changes these items (details in `container_v2_integration.md`): `extract --ek` required; no `.sig` file; signing keys are
`NAME.sigvk` / `NAME.sigsk.enc` (`sign-keygen --name`); new command `pin-add`; `extract --verify` takes no value and uses `--pin-store` and `--sender`.
Exit codes are unchanged (bad signature / no pinned key / wrong pinned key = 3).

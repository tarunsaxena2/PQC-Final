# D4 E1 rerun (liboqs) and the v2 byte table (Week 5)

Owner: Vaibhav Gautam. Tool: `tools/e1_v2_rerun.py`. Size model: `code/key_layer/sizes_v2.py`.
Output: `results/vaibhav/v2/e1_v2_<machine>_<date>.json` and `report/tables/vaibhav_byte_table_v2.md`.
The v7 files (`results/vaibhav/e1_vaibhav-laptop_20261208.json`, `report/tables/vaibhav_e1_bytes.md`) are **not touched**.

## 1. What the rerun measures

| Block | Content | Why |
|---|---|---|
| `kex` | ML-KEM-512/768/1024, X25519+ML-KEM-768, BB84-sim, Hybrid(ML-KEM-768+BB84-sim), **liboqs only** | headline rows (same method as v7 E1) |
| `sig` | ML-DSA-44/65/87: keygen, sign, verify (ms) and the signature size | cost of sender authentication |
| `keys_v2` | `derive_keys_v2` (five keys) | cost of the new key schedule |

30+ trials, 3 warm-ups, `time.perf_counter`, population standard deviation, one fresh process per row, no secrets written.
The tool refuses a real run if the pre-flight check warns (power plan not High performance, on battery, CPU busy):
fix that instead of using `--force`. The v7 machine-spec file recorded a Balanced plan and battery power; do not repeat that.

## 2. Procedure (Command Prompt, venv active, branch v2-hardening)

```
powercfg /setactive SCHEME_MIN
run_week5_vaibhav.bat dry        :: 3-trial dry run, goes to results\vaibhav\dry_run (ignored by git), never data
run_week5_vaibhav.bat e1         :: real run in the booked window, laptop plugged in, other apps closed
run_week5_vaibhav.bat table      :: rebuild the table after Uday's spec is frozen (no timing)
```

Order matters for the table: **first** put Uday's frozen container v2 numbers into
`notes/vaibhav/week5/container_v2_layout.json` (set `"assumed": false`), **then** run `e1`. Until then the table says
"ASSUMED layout".

## 3. Sizes that change against v7

| Item | v7 | v2 |
|---|---|---|
| Magic | 4 B plaintext `PQCS` | 0 B (removed) |
| Signature field | none | 2 B length + 3,309 B (ML-DSA-65) = 3,311 B |
| Body overhead | CBC: IV 16 + HMAC 32 = 48 B (+1 to 16 B padding) | AES-256-GCM: nonce 12 + tag 16 = 28 B, no padding |
| Encryption key | AES-128 (16 B) | AES-256 (32 B) |
| ML-KEM-768 fixed overhead | 1,147 B (2.22 % of 51,652 B) | 4,434 B (8.58 %) with ML-DSA-65 |
| X25519+ML-KEM-768 fixed overhead | 1,179 B (2.28 %) | 4,466 B (8.65 %) with ML-DSA-65 |

The v2 numbers use the assumed layout; they move if Uday's spec differs. Reed-Solomon parity and the sync marker
(Yatharth) come on top.

## 4. After the run

1. Open `report/tables/vaibhav_byte_table_v2.md`, check the machine line (power plan must say High performance).
2. Copy the sign / verify milliseconds into `report/claims/vaibhav_claims_rows_v8.csv` (rows V120 to V125, status open -> checked).
3. Send the byte table and the JSON path to Tarun for `final_results_v2.xlsx` (D4 merge).
4. Update 6.12a (D5): replace the `[E1v2 ...]` markers with the measured values.

# Week 5 (v8) checklist: Vaibhav, key layer

Branch: `v2-hardening` (never touch tag `audio-layer-final` or the v7 submission). Needs sir's approval before D1.
Run everything in Command Prompt from `C:\Users\Lenovo\PQC-Final` with the venv active.

| Day | Roadmap task | Output | Where it is | Needs from others |
|---|---|---|---|---|
| D1 | V8-2 authentication design note | design note | `notes/vaibhav/week5/day1_v8_2_sender_authentication_design.md` | Uday sizes the signature field (3,311 B with ML-DSA-65); Tarun maps `--sign` / `--verify`; Yatharth and Uday settle the keyed-header vs `--ct-file` question |
| D2 | V8-3 AES-256 option, hybrid-x25519 default, sign + verify | key layer v2 + unit tests | `code/key_layer/keys_v2.py`, `sender_auth.py`, `modes.py`, `keygen_tool.py`; `tests/test_v8_*.py`; handoff in `day2_v8_3_key_layer_v2.md` | Uday uses `keys.k_aes` (32 B) in `container_crypto`; Tarun switches the facade defaults |
| D3 | nonce / key-reuse checks, side-channel note, rerun T1-T4 and T16 with liboqs | checks + note + log | `day3_nonce_keyreuse_sidechannel_note.md`; `run_week5_vaibhav.bat tests` writes `results/vaibhav/v2/` | none |
| D4 | rerun E1 with liboqs, update byte table | E1 v2 JSON + byte table | `tools/e1_v2_rerun.py`; `report/tables/vaibhav_byte_table_v2.md`; `day4_e1_v2_rerun_and_byte_table.md` | Uday's frozen container v2 offsets (edit `container_v2_layout.json` first) |
| D5 | update 6.12a, tag the v2 key layer | section + tag | `report/sections/6_12a_threat_model_and_authentication_v8.md`; figure `report/figures/vaibhav_fig_6_12a_v8_sender_auth.png`; claims `report/claims/vaibhav_claims_rows_v8.csv` | Tarun merges claims rows |

## Commands (Command Prompt)

Start (D1, once approval is given):
```
cd C:\Users\Lenovo\PQC-Final
git switch main
git pull
git switch -c v2-hardening
git status
```

D2 (after copying the Week 5 files in):
```
python -m pytest tests -q
git add code\key_layer code\key_layer_cli.py tests tools run_week5_vaibhav.bat notes\vaibhav\week5 report
git commit -m "v8: key layer v2 (AES-256 option, labelled keys, hybrid default, ML-DSA sender authentication)"
git push origin v2-hardening
```

D3:
```
run_week5_vaibhav.bat tests
run_week5_vaibhav.bat demo
```

D4 (booked timing window, plugged in, High performance):
```
powercfg /setactive SCHEME_MIN
run_week5_vaibhav.bat dry
run_week5_vaibhav.bat e1
git add results\vaibhav\v2 report\tables\vaibhav_byte_table_v2.md notes\vaibhav\week5
git commit -m "v8: E1 v2 rerun, byte table v2, T1-T4 and T16 rerun with liboqs"
git push origin v2-hardening
```

D5 (after the 6.12a numbers are filled and the code and text match):
```
python -m pytest tests -q
git add report notes\vaibhav\week5
git commit -m "v8: section 6.12a updated"
git tag v2-key-layer
git push origin v2-hardening
git push origin v2-key-layer
```
(`v2-hardening-final` is Tarun's tag at the end of D5.)

## Done-when checks
- [ ] D1 note agreed by Uday, Tarun, Yatharth
- [ ] `python code\key_layer_cli.py v8-selftest` prints "v8-selftest passed"
- [ ] `run_week5_vaibhav.bat tests` shows T1-T4, T16 with `[liboqs-...]` ids and no failures
- [ ] `run_week5_vaibhav.bat demo` prints DEMO PASSED (log saved)
- [ ] E1 v2 JSON in `results\vaibhav\v2`, byte table machine line says High performance
- [ ] `container_v2_layout.json` has `"assumed": false`
- [ ] 6.12a: every `[E1v2: ...]` marker replaced; claims rows V115 to V125 filled
- [ ] tag `v2-key-layer` pushed

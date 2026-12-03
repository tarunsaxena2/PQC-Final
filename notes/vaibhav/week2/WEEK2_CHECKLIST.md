# Vaibhav Week 2 checklist (plan v7)

| Day | Plan task | Output | Where | Status |
|---|---|---|---|---|
| 1 | Back-end selector, `--backend`, print active back-end, keygen tool | selector + flag + keygen tool | `code/key_layer/selector.py`, `keygen_tool.py`, `code/key_layer_cli.py`; `day1_selector_and_keygen.md` | Code + tests ready |
| 2 | derive_keys 64 B, BB84-sim, hybrid combiner, simulated-QKD key file, X25519 + ML-KEM-768, T1, T4 | modules + passing T1, T4 | `modes.py`, `hybrid_x25519.py`, `bb84_sim.py`; `day2_modes_hybrid_and_bb84.md` | Code + tests ready. Open: 1120 B header question |
| 3 | T2, T3, T16 + simulator regression log | passing tests + log | `tests/test_t*.py`; `tools/run_bb84_regression.py` | Tests ready. Run the log script |
| 4 | Integration day: key layer integrated, safe dk storage, zeroise | key layer integrated + storage + zeroise | `dk_storage.py`, `interface.py`; `day4_dk_storage_and_zeroise.md` | Code ready. Integration needs Tarun |
| 5 | Ring review of Yatharth's audio layer + T7 to T10; download refs 1 to 9 (70%+) | review comments + refs | `day5_ring_review_and_references.md`; `tools/refs_download.py` | Checklist + script ready. You do the review |

Not possible by file: the review itself, the integration day with Tarun, opening the downloaded PDFs.
Not implemented: Windows DPAPI (optional in the plan; icacls is done).
Not run here: tests that need liboqs (my sandbox has none) and the Windows icacls call. They run on your machine.

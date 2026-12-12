# 5.1 Implementation overview

| Layer | Files (dev-vaibhav branch) | Owner |
|---|---|---|
| Key | code/key_layer/ (selector, liboqs_backend, pure_backend, openssl_backend, bb84_sim, hybrid_x25519, modes, dk_storage, signing) | Vaibhav |
| Audio | code/audio_layer/audio_core.py | Yatharth |
| Container | code/container.py, container_header.py, container_crypto.py | Uday |
| Tool | code/facade_real.py, tool_cli_real.py, gui_real.py, pqc_stego_benchmark.py | Tarun |
| Benchmark | tools/harness.py, e1_key_exchange.py, e2_pipeline.py, e4_qber_sweep.py, merge_results.py, make_report_tables.py | Tarun, Vaibhav |
| Tests | tests/ (pytest) | all |

The facade hide(carrier, file, ek, level, mode) and extract(stego, dk) is the only entry point used by the CLI and the GUI, so the interface stayed fixed while the layers behind it changed. All paths use pathlib and all file I/O is binary. The code snippets quoted in 5.1 to 5.5 are copied from the frozen repository in Week 4 Day 1 (tools/extract_snippets.py).

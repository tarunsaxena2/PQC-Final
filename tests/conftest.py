import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))


import pytest

# Week 6 (v9, F-13): "auto" means liboqs only, so the tests below cannot run without it.
# They are skipped on such a machine. Tests that name their back-end are not affected.
NEEDS_LIBOQS = {
    "test_dashboard_compare.py": ("test_three_audio_page_with_hidden_audio",
                                  "test_three_audio_page_when_hidden_data_is_not_audio"),
    "test_e8_v2.py": ("test_e8_v2_script_runs_and_every_case_is_clean",),
    "test_facade_real.py": ("test_other_levels", "test_wrong_key_pair_fails_cleanly_no_output",
                            "test_missing_qkd_file_on_hide_and_on_extract", "test_damaged_stego_is_rejected",
                            "test_max_payload_is_exact"),
    "test_gui_smoke.py": ("test_benchmark_tab_runs_a_command_and_logs_output",),
    "test_hybrid_x25519.py": ("test_hybrid_changes_if_either_half_is_altered", "test_hybrid_wrong_lengths",
                              "test_header_accepts_1120_byte_ciphertext"),
    "test_stego_dashboard.py": ("test_round_trip", "test_wrong_passphrase_and_damage",
                                "test_decrypt_own_file_and_key_trace", "test_file_hide_and_steganalysis",
                                "test_app_remembers_what_it_hid"),
    "test_tool_cli_real.py": ("test_backends_and_capacity", "test_selftest_exits_zero"),
    "test_v8_key_reuse.py": ("test_hybrid_fresh_encapsulation_and_ephemeral_x25519",
                             "test_new_session_gives_new_keys_for_every_purpose"),
}


def pytest_collection_modifyitems(config, items):
    from key_layer.selector import available_backends
    if "liboqs" in available_backends():
        return
    skip = pytest.mark.skip(reason="needs liboqs (the default back-end)")
    for item in items:
        name = getattr(item, "originalname", None) or item.name
        if name in NEEDS_LIBOQS.get(item.path.name, ()):
            item.add_marker(skip)

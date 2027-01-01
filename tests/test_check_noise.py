import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_noise as C  # type: ignore # noqa: E402


def raw(scheme, payload, vals):
    return [{"scheme": scheme, "payload_bytes": payload, "t_total_ms": v} for v in vals]


def test_e2_flags_the_whole_row_slowdown_from_the_dry_run():
    slow = raw("PQC (ML-KEM-768)", 16384, [478.6, 472.5, 571.9])      # the real dry-run trials
    ok = raw("PQC (ML-KEM-1024)", 16384, [181, 182, 183]) + raw("Hybrid (ML-KEM-768 + BB84-sim)", 16384, [178, 177, 180])
    flags, n = C.check_e2(slow)
    assert flags == []                                  # alone it looks consistent: equally slow, small spread
    flags, n = C.check_e2(slow + ok)
    assert n == 3 and len(flags) == 1 and "whole row" in flags[0] and "ML-KEM-768" in flags[0]
    mixed = raw("PQC (ML-KEM-768)", 16384, [180, 182, 181, 500, 183])
    flags, _ = C.check_e2(mixed)
    assert len(flags) == 1 and "16 KiB" in flags[0]


def test_e2_quiet_rows_pass():
    flags, _ = C.check_e2(raw("QKD (BB84-sim)", 1024, [150, 152, 151, 149, 153]))
    assert flags == []


def test_e1_ignores_bb84_and_hybrid_flags_noisy_ml_kem():
    rows = [{"scheme": "BB84-sim", "backend": "simulation", "total_ms": 1.0, "total_std_ms": 0.9},
            {"scheme": "ML-KEM-768", "backend": "liboqs", "total_ms": 1.0, "total_std_ms": 0.5},
            {"scheme": "ML-KEM-512", "backend": "liboqs", "total_ms": 1.0, "total_std_ms": 0.05}]
    flags, n = C.check_e1(rows)
    assert n == 3 and len(flags) == 1 and "ML-KEM-768" in flags[0]


def test_main_exit_codes(tmp_path):
    good = tmp_path / "g.json"
    good.write_text(json.dumps({"meta": {}, "pipeline_raw": raw("a", 1024, [100, 101, 99, 100])}))
    bad = tmp_path / "b.json"
    bad.write_text(json.dumps({"meta": {}, "pipeline_raw": raw("a", 1024, [100, 101, 99, 400])}))
    assert C.main([str(good)]) == 0 and C.main([str(bad)]) == 1


def test_missing_file_is_a_clean_message_and_wildcards_work(tmp_path, capsys):
    assert C.main([str(tmp_path / "nope.json")]) == 1
    assert "file not found" in capsys.readouterr().out
    g = tmp_path / "e2_a.json"
    g.write_text(json.dumps({"meta": {}, "pipeline_raw": raw("a", 1024, [100, 101, 99, 100])}))
    assert C.main([str(tmp_path / "e2_*.json")]) == 0

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_report_tables as M  # noqa: E402

META = {"cpu": "TestCPU", "cores_physical": 8, "ram_gib": 16, "platform": "Windows", "python": "3.14.5",
        "liboqs_version": "0.16.0", "cryptography": "50.0.2", "power_plan": "High performance", "date": "2026-12-08",
        "qubits_per_session": 8192, "abort_qber": 0.11, "max_sessions": 6, "dry_run": False}
E1 = {"meta": META, "kex": [
    {"scheme": "ML-KEM-768", "backend": "liboqs", "pk_bytes": 1184, "sk_bytes": 2400, "ct_bytes": 1088, "wire_bytes": 2272,
     "ss_bytes": 32, "keygen_ms": 0.2, "encaps_ms": 0.2, "decaps_ms": 0.2, "total_ms": 0.6, "total_std_ms": 0.05,
     "peak_mem_kib": 12.5, "trials": 100, "b_pqc_bytes": 2272, "proc_baseline_mib": 40.0, "proc_peak_mib": 40.2,
     "proc_delta_mib": 0.2, "proc_mem_kind": "peak_wset", "mem_mode": "isolated"},
    {"scheme": "BB84-sim", "backend": "simulation", "pk_bytes": 0, "sk_bytes": 0, "ct_bytes": 0, "wire_bytes": 650,
     "ss_bytes": 16, "keygen_ms": 0.0, "encaps_ms": 0.0, "decaps_ms": 0.0, "total_ms": 0.7, "total_std_ms": 0.2,
     "peak_mem_kib": 30.0, "trials": 100, "b_pqc_bytes": 0, "b_qkd_bytes": 650.0, "proc_baseline_mib": 40.0,
     "proc_peak_mib": 40.9, "proc_delta_mib": 0.9, "proc_mem_kind": "peak_wset", "mem_mode": "isolated"}]}


def e2_row(scheme, kb):
    return {"scheme": scheme, "backend": "liboqs", "payload_bytes": kb * 1024, "embedded_bits": 9000, "capacity_bits": 413280,
            "util_pct": 2.2, "wire_bytes": 2272.0, "t_kx_ms": 0.7, "t_kdf_ms": 0.05, "t_aes_ms": 0.3, "t_embed_ms": 70.0,
            "t_extract_ms": 50.0, "t_total_ms": 121.0, "t_total_std_ms": 1.0, "snr_db": 60.0, "psnr_db": 90.0, "ber": 0.0,
            "ok": True, "pipeline_peak_mib": 3.0, "rho": 0.006, "wire_pct_payload": 100.0 * 2272 / (kb * 1024),
            "wire_pct_16kib": 100.0 * 2272 / 16384, "proc_baseline_mib": 40.0, "proc_peak_mib": 45.0,
            "proc_delta_mib": 5.0, "proc_mem_kind": "peak_wset", "mem_mode": "isolated", "trials": 30}


E2 = {"meta": META, "pipeline": [e2_row(s, kb) for s in ("PQC (ML-KEM-768)", "QKD (BB84-sim)") for kb in (1, 8)]}
E4 = {"meta": META, "qber": [{"qber_pct": q, "time_ms": 1.0, "sifted": 1000.0, "leaked": 200.0, "classical_bytes": 600.0,
                              "sessions": 1.0, "success_rate": s, "trials": 30} for q, s in ((0.0, 1.0), (11.0, 0.9), (13.0, 0.0))]}


@pytest.fixture()
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "TABLES", tmp_path / "t")
    monkeypatch.setattr(M, "FIGS", tmp_path / "f")
    return tmp_path


def test_tables_contain_the_numbers_from_the_json(out):
    made = M.e1_tables(E1) + M.e2_tables(E2) + M.e4_table(E4)
    assert len(made) == 6 and all(p.exists() for p in made)
    t = (out / "t" / "vaibhav_e1_bytes.md").read_text(encoding="utf-8")
    assert "2272" in t and "650.0" in t and "liboqs (headline)" in t and "13.87" in t     # 2272 / 16384 = 13.87 %
    t = (out / "t" / "vaibhav_e4_qber.md").read_text(encoding="utf-8")
    assert "90%" in t and "0%" in t and "8192 qubits" in t
    t = (out / "t" / "vaibhav_e2_stages.md").read_text(encoding="utf-8")
    assert "0.0060" in t and "TestCPU" in t


def test_figures_are_written(out):
    made = M.figures(E1, E2, E4)
    assert {p.name for p in made} == {"vaibhav_e4_qber.png", "vaibhav_e2_time.png", "vaibhav_e2_rho.png", "vaibhav_e1_latency.png"}
    assert all(p.stat().st_size > 5000 for p in made)


def test_dry_run_files_are_refused(tmp_path):
    p = tmp_path / "e1.json"
    p.write_text(json.dumps({"meta": dict(META, dry_run=True), "kex": []}), encoding="utf-8")
    with pytest.raises(SystemExit):
        M.load(str(p), "E1")
    with pytest.raises(SystemExit):
        M.load(str(tmp_path / "missing.json"), "E1")

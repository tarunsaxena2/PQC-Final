"""E2 runner: rows follow the Pipeline sheet plus the v7 columns; real layers; no secrets."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("psutil")
pytest.importorskip("container_crypto")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
e2 = pytest.importorskip("e2_pipeline")
from key_layer import benchlib as B  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    out = {}
    for scheme, level in e2.SCHEMES:
        r, raw = e2.run_scheme(scheme, level, "pure-python", None, trials=2, payload_kb=[1, 4], warmups=1)
        out[(scheme, level)] = (r, raw)
    return out


def test_all_columns_present_and_no_secrets(rows):
    for r, raw in rows.values():
        for row in r:
            assert all(k in row for k in e2.FULL_KEYS), [k for k in e2.FULL_KEYS if k not in row]
            B.validate_no_secrets(row)
        B.validate_no_secrets(raw)
    assert sum(len(r) for r, _ in rows.values()) == 8              # 4 schemes x 2 payload sizes


def test_pipeline_round_trips_through_the_real_container(rows):
    for r, raw in rows.values():
        assert all(row["ok"] for row in r) and all(x["ok"] for x in raw)
        assert all(row["ber"] == 0.0 for row in r)


def test_wire_bytes_and_percentages(rows):
    pqc768, pqc1024 = rows[("PQC", 768)][0][0], rows[("PQC", 1024)][0][0]
    qkd, hyb = rows[("QKD", 768)][0][0], rows[("HYBRID", 768)][0][0]
    assert pqc768["wire_bytes"] == 2272 and pqc1024["wire_bytes"] == 3136         # pk + ct
    assert qkd["wire_bytes"] < pqc768["wire_bytes"] < hyb["wire_bytes"]           # PQC sends more bytes than QKD-sim
    for row in (pqc768, qkd, hyb):
        assert row["wire_pct_16kib"] == pytest.approx(100.0 * row["wire_bytes"] / 16384)
        assert row["wire_pct_payload"] == pytest.approx(100.0 * row["wire_bytes"] / row["payload_bytes"])


def test_rho_is_the_key_exchange_share(rows):
    for r, _ in rows.values():
        for row in r:
            assert 0 < row["rho"] < 1
            assert row["rho"] == pytest.approx(row["t_kx_ms"] / row["t_total_ms"])
            assert row["t_total_ms"] == pytest.approx(row["t_kx_ms"] + row["t_kdf_ms"] + row["t_aes_ms"]
                                                      + row["t_embed_ms"] + row["t_extract_ms"])


def test_memory_columns_and_labels(rows):
    row = rows[("PQC", 768)][0][0]
    assert row["mem_mode"] == "isolated" and row["proc_mem_kind"] in ("peak_wset", "rss")
    assert row["pipeline_peak_mib"] > 0
    if row["proc_mem_kind"] == "rss":
        assert row["proc_delta_mib"] is None
    assert rows[("QKD", 768)][0][0]["backend"] == "simulation"
    assert rows[("PQC", 768)][0][0]["scheme"] == "PQC (ML-KEM-768)"


def test_oversized_payload_is_skipped_not_crashed():
    r, _ = e2.run_scheme("PQC", 768, "pure-python", None, trials=1, payload_kb=[1, 1000], warmups=0)
    assert [x["payload_bytes"] for x in r] == [1024]

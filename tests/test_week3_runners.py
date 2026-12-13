"""Week 3: E1 / E4 rows follow Tarun's JSON format; no secrets; runner child works."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("psutil")
from key_layer import benchlib as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_validate_no_secrets():
    B.validate_no_secrets({"sk_bytes": 2400, "ss_bytes": 32, "meta": {"cpu": "x"}, "rows": [{"scheme": "a"}]})
    for bad in ({"sk": 1}, {"nested": {"Passphrase": "x"}}, {"rows": [{"dk": 1}]}, {"ok": b"\x00"}):
        with pytest.raises(ValueError):
            B.validate_no_secrets(bad)


@pytest.mark.parametrize("scheme,backend", [("ML-KEM-512", "pure-python"), ("ML-KEM-768", "pure-python"),
                                            ("X25519+ML-KEM-768", "pure-python")])
def test_e1_row_has_all_format_keys(scheme, backend):
    row = B.run_kex_row(scheme, backend, trials=3, warmups=1)
    assert all(k in row for k in B.E1_ROW_KEYS)
    B.validate_no_secrets(row)
    assert row["backend"] == "pure" and row["trials"] == 3 and row["mem_mode"] == "isolated"
    assert row["b_pqc_bytes"] == row["wire_bytes"] == row["pk_bytes"] + row["ct_bytes"]
    assert row["total_ms"] > 0 and row["peak_mem_kib"] > 0
    assert row["proc_mem_kind"] in ("peak_wset", "rss")
    if row["proc_mem_kind"] == "rss":
        assert row["proc_delta_mib"] is None            # the format wants null where there is no peak_wset


def test_e1_sizes_match_fips203_and_hybrid():
    r = B.run_kex_row("ML-KEM-768", "pure-python", 3, 1)
    assert (r["pk_bytes"], r["sk_bytes"], r["ct_bytes"], r["wire_bytes"], r["ss_bytes"]) == (1184, 2400, 1088, 2272, 32)
    h = B.run_kex_row("X25519+ML-KEM-768", "pure-python", 3, 1)
    assert (h["pk_bytes"], h["ct_bytes"], h["wire_bytes"]) == (1216, 1120, 2336)


def test_bb84_and_hybrid_rows():
    r = B.run_kex_row("BB84-sim", "simulation", 3, 1)
    assert r["backend"] == "simulation" and r["qubits"] == 2048 and r["sessions"] >= 1
    assert r["b_qkd_bytes"] > 0 and r["pk_bytes"] == r["ct_bytes"] == 0 and r["ss_bytes"] == 16
    h = B.run_kex_row("Hybrid(ML-KEM-768+BB84-sim)", "pure-python", 3, 1)
    assert h["b_qkd_bytes"] > 0 and h["bb84_ms"] > 0 and h["wire_bytes"] > 2272


def test_schemes_list_covers_the_plan():
    names = [s for s, _ in B.schemes_and_backends()]
    for need in ("ML-KEM-512", "ML-KEM-768", "ML-KEM-1024", "X25519+ML-KEM-768", "BB84-sim"):
        assert need in names
    assert any(n.startswith("Hybrid(") for n in names)


def test_e4_rows():
    rows = B.run_qber_sweep(trials=3, points_pct=[0.0, 2.0, 13.0], qubits=2048, log=lambda s: None)
    assert [r["qber_pct"] for r in rows] == [0.0, 2.0, 13.0]
    for r in rows:
        assert all(k in r for k in B.E4_ROW_KEYS) and 0 <= r["success_rate"] <= 1 and r["trials"] == 3
    assert rows[0]["success_rate"] == 1.0 and rows[-1]["success_rate"] == 0.0     # above the 11% abort limit
    assert rows[-1]["sessions"] == 6
    B.validate_no_secrets(rows)


def test_meta_has_required_keys():
    meta = B.collect_meta("all")
    assert all(k in meta for k in B.META_KEYS)
    B.validate_no_secrets(meta)


def test_runner_child_prints_a_row():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "e1_key_exchange.py"), "--child", "--scheme",
                        "ML-KEM-512", "--backend", "pure-python", "--trials", "3"], capture_output=True, text=True, timeout=120)
    line = next(l for l in r.stdout.splitlines() if l.startswith("ROW:"))
    row = json.loads(line[4:])
    assert row["scheme"] == "ML-KEM-512" and row["trials"] == 3


def test_write_json_refuses_secrets(tmp_path):
    with pytest.raises(ValueError):
        B.write_json(tmp_path / "x.json", {"meta": {}, "kex": [{"dk": "abc"}]})
    assert not (tmp_path / "x.json").exists()
    p = B.write_json(tmp_path / "ok.json", {"meta": {"a": 1}, "kex": []})
    assert json.loads(p.read_text(encoding="utf-8"))["meta"]["a"] == 1

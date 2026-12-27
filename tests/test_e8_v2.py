"""E8 v2 (container v2): the script runs on the real facade, every failure case fails cleanly, and the timing tool's medians keep rows apart."""
import csv
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import v2_timing_window as W  # noqa: E402

pytestmark = pytest.mark.skipif(not (ROOT / "audio" / "carriers").exists() or not list((ROOT / "audio" / "carriers").glob("*.wav")),
                                reason="no carrier WAV files")


def test_e8_v2_script_runs_and_every_case_is_clean(tmp_path):
    out = tmp_path / "e8.csv"
    r = subprocess.run([sys.executable, str(ROOT / "experiments" / "e8_roundtrip_v2.py"), "--clips-limit", "1", "--sizes", "1024",
                        "--reps", "1", "--out", str(out)], capture_output=True, text=True, timeout=280)
    assert r.returncode == 0, r.stderr[-600:]
    rows = list(csv.DictReader(open(out, newline="", encoding="utf-8")))
    assert rows and {"clip", "mode", "cipher", "signed", "level", "payload_B", "overhead_B", "hide_ms_mean", "extract_ms_mean"} <= set(rows[0])
    modes = {r["mode"] for r in rows}
    assert modes == {"pqc", "hybrid-x25519", "hybrid-qkdsim"}
    for r in rows:
        assert r["roundtrip_identical"] == "True", r
        for col in ("wrong_key", "damaged_wav", "no_qkd_key_file", "wrong_sender"):
            v = r[col]
            assert v == "n/a" or v.startswith("clean_fail:"), (col, v)
            assert "OUTPUT_FILE_LEFT" not in v and "WRONG_BYTES" not in v
        assert float(r["hide_ms_mean"]) > 0 and float(r["extract_ms_mean"]) > 0
    unsigned = [int(r["overhead_B"]) for r in rows if r["signed"] == "no"]
    assert set(unsigned) == {1162}                              # same container bytes in all three modes
    signed = [int(r["overhead_B"]) for r in rows if r["signed"] == "yes"]
    assert not signed or set(signed) == {4471}                  # 1162 + ML-DSA-65 signature 3309
    assert all(r["wrong_sender"] == "n/a" for r in rows if r["signed"] == "no")


def test_median_keeps_modes_and_signed_rows_apart():
    def table(t):
        rows = []
        for mode in ("pqc", "hybrid-x25519"):
            for signed in ("no", "yes"):
                base = {"pqc": 10, "hybrid-x25519": 20}[mode] + (100 if signed == "yes" else 0)
                rows.append({"clip": "a.wav", "mode": mode, "cipher": "AES-256-GCM (v2)", "signed": signed, "level": 768,
                             "payload_B": 1024, "hide_ms_mean": float(base + t), "extract_ms_mean": float(base), "roundtrip_identical": True})
        return rows
    med = W.median_e8([table(1), table(5), table(3)])
    got = {(r["mode"], r["signed"]): r["hide_ms_mean"] for r in med}
    assert got == {("pqc", "no"): 13.0, ("pqc", "yes"): 113.0, ("hybrid-x25519", "no"): 23.0, ("hybrid-x25519", "yes"): 123.0}
    assert all(r["roundtrip_identical"] is True for r in med)


def test_median_refuses_runs_that_do_not_match():
    a = [{"clip": "a.wav", "mode": "pqc", "cipher": "c", "signed": "no", "level": 768, "payload_B": 1024, "hide_ms_mean": 1.0}]
    b = [{"clip": "a.wav", "mode": "pqc", "cipher": "c", "signed": "no", "level": 768, "payload_B": 2048, "hide_ms_mean": 1.0}]
    with pytest.raises(ValueError):
        W.median_e8([a, b])


def test_median_still_works_for_the_container_only_e8_of_tarun():
    """experiments/e8_v2_container.py rows have no clip / mode / signed columns: they must still be matched one to one."""
    def table(t):
        return [{"cipher": c, "level": lv, "payload_B": n, "pack_ms_mean": float(10 * lv + t), "overhead_B": 1162}
                for c in ("GCM v2 unsigned", "GCM v2 + 3309 B stand-in signature field") for lv in (2, 3) for n in (1024, 4096)]
    med = W.median_e8([table(1), table(9), table(5)])
    assert len(med) == 8
    assert {(r["cipher"], r["level"], r["payload_B"]): r["pack_ms_mean"] for r in med}[("GCM v2 unsigned", 2, 1024)] == 25.0
    assert all(r["overhead_B"] == 1162 for r in med)

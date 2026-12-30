"""Tests for tools/merge_results.py: merge per-experiment JSON files, tolerate extra rows and keys."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "code"
TOOL = ROOT / "docs" / "week1_week2" / "tools" / "merge_results.py"
if not TOOL.exists():
    TOOL = ROOT / "tools" / "merge_results.py"
SCRIPT = CODE / "pqc_stego_benchmark.py"


def bench(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, cwd=ROOT, timeout=900)


@pytest.fixture(scope="module")
def parts(tmp_path_factory):
    d = tmp_path_factory.mktemp("merge")
    for exp in ("E1", "E2", "E4"):
        r = bench("--cli", "--quick", "--only", exp, "--out", str(d / (exp + ".xlsx")), "--json", str(d / (exp.lower() + ".json")))
        assert r.returncode == 0, r.stderr[-400:]
    return d


def test_merge_three_experiment_files(parts, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    out_x, out_j = tmp_path / "m.xlsx", tmp_path / "m.json"
    r = subprocess.run([sys.executable, str(TOOL), str(out_x), str(out_j), str(parts / "e1.json"),
                        str(parts / "e2.json"), str(parts / "e4.json")], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-500:]
    data = json.loads(out_j.read_text(encoding="utf-8"))
    assert data["kex"] and data["pipeline"] and data["qber"]
    wb = openpyxl.load_workbook(out_x)
    assert "Sources" in wb.sheetnames
    assert wb["Sources"].max_row == 4          # header + 3 files


def test_extra_rows_keys_and_bom_are_tolerated(parts, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    e1 = json.loads((parts / "e1.json").read_text(encoding="utf-8"))
    e4 = json.loads((parts / "e4.json").read_text(encoding="utf-8"))
    extra = dict(e1["kex"][1], scheme="X25519+ML-KEM-768", backend="liboqs", bb84_ms=1.5, unknown_key="ignored")
    e1["kex"].append(extra)
    e1["kex"].append(dict(e1["kex"][0], scheme="Hybrid(ML-KEM-768+BB84-sim)", backend="liboqs", qubits=2048, sessions=1.0, bb84_ms=2.0))
    e4["qber"] = [dict(r, time_std_ms=0.1, trials=30) for r in e4["qber"]]
    e4["qber"].insert(0, dict(e4["qber"][0], qber_pct=13.0))   # out of order on purpose
    e4["qber"].append(dict(e4["qber"][0], qber_pct=0.0))
    f1, f4 = tmp_path / "v1.json", tmp_path / "v4.json"
    f1.write_text(json.dumps(e1), encoding="utf-8-sig")          # with a BOM, as a PowerShell redirect would write it
    f4.write_text(json.dumps(e4), encoding="utf-8")
    out_x, out_j = tmp_path / "x.xlsx", tmp_path / "x.json"
    r = subprocess.run([sys.executable, str(TOOL), str(out_x), str(out_j), str(f1), str(f4)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-500:]
    wb = openpyxl.load_workbook(out_x)
    hdr = [c.value for c in wb["KeyExchange"][1]]
    for col in ("bb84_ms", "qubits", "sessions"):
        assert col in hdr
    assert "time_std_ms" in [c.value for c in wb["QBER_Sweep"][1]]
    pct = [row[0] for row in wb["QBER_Sweep"].iter_rows(min_row=2, values_only=True)]
    assert pct == sorted(pct) and pct[0] == 0.0 and pct[-1] == 13.0
    merged = json.loads(out_j.read_text(encoding="utf-8"))
    assert any(r["scheme"] == "X25519+ML-KEM-768" for r in merged["kex"])


def test_secret_keys_are_removed(parts, tmp_path):
    e1 = json.loads((parts / "e1.json").read_text(encoding="utf-8"))
    e1["kex"][0]["sk"] = "deadbeef"
    e1["meta"]["passphrase"] = "oops"
    f = tmp_path / "s.json"
    f.write_text(json.dumps(e1), encoding="utf-8")
    out_x, out_j = tmp_path / "s.xlsx", tmp_path / "s.json.out"
    r = subprocess.run([sys.executable, str(TOOL), str(out_x), str(out_j), str(f)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-500:]
    text = out_j.read_text(encoding="utf-8")
    assert "deadbeef" not in text and "oops" not in text


def test_hygiene_tool_finds_and_fixes_bom_and_conflicts(tmp_path):
    hyg = TOOL.parent / "check_repo_hygiene.py"
    (tmp_path / "ok.py").write_text("print(1)\n", encoding="utf-8")
    (tmp_path / "bom8.py").write_bytes(b"\xef\xbb\xbfprint(2)\n")
    (tmp_path / "bom16.csv").write_bytes("a,b\n1,2\n".encode("utf-16"))
    (tmp_path / ".gitignore").write_text("a\n<<<<<<< HEAD\nb\n=======\nc\n>>>>>>> main\n", encoding="utf-8")
    (tmp_path / "skip").mkdir()
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "ignored.py").write_bytes(b"\xef\xbb\xbfx = 1\n")
    r = subprocess.run([sys.executable, str(hyg), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 1
    assert "bom8.py" in r.stdout and "bom16.csv" in r.stdout and "CONFLICT" in r.stdout
    assert "ignored.py" not in r.stdout and "ok.py" not in r.stdout
    r = subprocess.run([sys.executable, str(hyg), str(tmp_path), "--fix-bom"], capture_output=True, text=True)
    assert (tmp_path / "bom8.py").read_bytes() == b"print(2)\n"
    assert (tmp_path / "bom16.csv").read_bytes().replace(b"\r\n", b"\n") == b"a,b\n1,2\n"
    assert r.returncode == 1                      # the conflict markers are still there

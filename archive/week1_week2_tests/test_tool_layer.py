"""
Tool-layer tests (T3 JSON without secrets, T13 selftest and quick run, harness flags, facade).
Run from the repo root with the venv active:   python -m pytest tests -q
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "code"
SCRIPT = CODE / "pqc_stego_benchmark.py"
SECRET_KEYS = {"sk", "ss", "ikm", "key", "k_aes", "k_perm", "k_mac", "dk", "secret",
               "password", "passphrase", "private_key"}
sys.path.insert(0, str(CODE))


def run(*args, timeout=900):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True,
                          text=True, timeout=timeout, cwd=ROOT)


def all_keys(obj, acc=None):
    acc = set() if acc is None else acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(str(k).lower())
            all_keys(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            all_keys(v, acc)
    return acc


@pytest.fixture(scope="module")
def quick(tmp_path_factory):
    d = tmp_path_factory.mktemp("quick")
    proc = run("--cli", "--quick", "--out", str(d / "q.xlsx"), "--json", str(d / "q.json"))
    return proc, d


def test_t13_selftest_exits_zero():
    assert run("--selftest").returncode == 0


def test_t13_cli_quick_exits_zero(quick):
    proc, d = quick
    assert proc.returncode == 0, proc.stderr[-500:]
    assert (d / "q.xlsx").exists() and (d / "q.json").exists()


def test_t3_json_has_no_secrets(quick):
    _, d = quick
    data = json.loads((d / "q.json").read_text(encoding="utf-8"))
    assert not (all_keys(data) & SECRET_KEYS)


def test_workbook_has_v7_columns(quick):
    openpyxl = pytest.importorskip("openpyxl")
    _, d = quick
    wb = openpyxl.load_workbook(d / "q.xlsx")
    pipe = [c.value for c in wb["Pipeline"][1]]
    kex = [c.value for c in wb["KeyExchange"][1]]
    for col in ("rho", "wire_pct_payload", "wire_pct_16kib", "proc_baseline_mib", "proc_delta_mib", "mem_mode"):
        assert col in pipe, col
    for col in ("b_pqc_bytes", "b_qkd_bytes", "proc_peak_mib"):
        assert col in kex, col
    summary = " ".join(str(c.value) for row in wb["Summary"].iter_rows() for c in row if c.value is not None)
    for name in ("cryptography", "scipy", "psutil"):
        assert name in summary, name


def test_only_flag_runs_one_experiment(tmp_path):
    out = tmp_path / "e4.json"
    proc = run("--cli", "--quick", "--only", "E4", "--out", str(tmp_path / "e4.xlsx"), "--json", str(out))
    assert proc.returncode == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["qber"] and not data["kex"] and not data["pipeline"]


def test_unknown_experiment_is_rejected():
    assert run("--cli", "--only", "E12").returncode == 2


def test_unimplemented_experiment_is_reported_as_skipped(tmp_path):
    out = tmp_path / "s.json"
    assert run("--cli", "--quick", "--only", "E4,E5", "--out", str(tmp_path / "s.xlsx"), "--json", str(out)).returncode == 0
    assert "E5" in json.loads(out.read_text(encoding="utf-8"))["skipped"]


def test_isolate_merges_experiments_from_fresh_processes(tmp_path):
    out = tmp_path / "iso.json"
    proc = run("--cli", "--quick", "--isolate", "--only", "E1,E4", "--out", str(tmp_path / "iso.xlsx"), "--json", str(out))
    assert proc.returncode == 0, proc.stderr[-500:]
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data["kex"]) >= 2 and data["qber"]
    assert all(r["mem_mode"] == "isolated" for r in data["kex"])
    assert not data["skipped"]


def test_facade_mock_selftest():
    import facade_mock
    facade_mock._selftest()


def cli(args, env_extra=None):
    import os
    env = dict(os.environ)
    env.pop("PQC_STEGO_PASSPHRASE", None)
    env["PQC_STEGO_NO_PROMPT"] = "1"      # a test must never wait for a typed passphrase (getpass ignores stdin on Windows)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, str(CODE / "tool_cli.py")] + args, capture_output=True,
                          text=True, env=env, stdin=subprocess.DEVNULL)


def test_cli_hide_extract_round_trip_with_passphrase(tmp_path):
    carrier, msg = tmp_path / "c.wav", tmp_path / "m.txt"
    carrier.write_bytes(b"RIFFfake")
    msg.write_bytes(b"cli round trip")
    kd, st, got = tmp_path / "keys", tmp_path / "s.bin", tmp_path / "got.txt"
    good = {"PQC_STEGO_PASSPHRASE": "correct horse"}
    assert cli(["keygen", "--level", "768", "--out-dir", str(kd)], good).returncode == 0
    assert cli(["hide", "--carrier", str(carrier), "--file", str(msg), "--ek", str(kd / "ek_768.bin"),
                "--mode", "pqc", "--out", str(st)]).returncode == 0          # hide needs no passphrase
    assert cli(["extract", "--stego", str(st), "--dk", str(kd / "dk_768.bin"), "--out", str(got)], good).returncode == 0
    assert got.read_bytes() == msg.read_bytes()


def test_cli_wrong_and_weak_passphrase_fail_cleanly(tmp_path):
    carrier, msg = tmp_path / "c.wav", tmp_path / "m.txt"
    carrier.write_bytes(b"RIFFfake")
    msg.write_bytes(b"x")
    kd, st, got = tmp_path / "keys", tmp_path / "s.bin", tmp_path / "got.txt"
    assert cli(["keygen", "--out-dir", str(tmp_path / "weak")], {"PQC_STEGO_PASSPHRASE": "short"}).returncode == 1
    assert not (tmp_path / "weak" / "dk_768.bin").exists()
    assert cli(["keygen", "--out-dir", str(kd)], {"PQC_STEGO_PASSPHRASE": "correct horse"}).returncode == 0
    assert cli(["hide", "--carrier", str(carrier), "--file", str(msg), "--ek", str(kd / "ek_768.bin"), "--out", str(st)]).returncode == 0
    r = cli(["extract", "--stego", str(st), "--dk", str(kd / "dk_768.bin"), "--out", str(got)], {"PQC_STEGO_PASSPHRASE": "wrong passphrase"})
    assert r.returncode == 1 and "Wrong passphrase" in r.stdout and not got.exists()
    # no passphrase available and prompting forbidden: clean error at once, no prompt, no traceback
    r = cli(["extract", "--stego", str(st), "--dk", str(kd / "dk_768.bin"), "--out", str(got)])
    assert r.returncode == 1 and "Traceback" not in r.stderr and "No passphrase given" in r.stdout


def test_cli_hybrid_qkdsim_without_key_file_fails(tmp_path):
    carrier, msg = tmp_path / "c.wav", tmp_path / "m.txt"
    carrier.write_bytes(b"RIFFfake")
    msg.write_bytes(b"x")
    kd = tmp_path / "keys"
    assert cli(["keygen", "--out-dir", str(kd)], {"PQC_STEGO_PASSPHRASE": "correct horse"}).returncode == 0
    r = cli(["hide", "--carrier", str(carrier), "--file", str(msg), "--ek", str(kd / "ek_768.bin"),
             "--mode", "hybrid-qkdsim", "--out", str(tmp_path / "x.bin")])
    assert r.returncode == 1


def test_level_mapping_is_in_one_place():
    import facade_mock
    assert facade_mock.LEVEL_TO_HEADER == {512: 1, 768: 2, 1024: 3}
    assert [facade_mock.header_level(x) for x in (512, 768, 1024)] == [1, 2, 3]
    assert facade_mock.normalize_backend("pure") == "pure-python"


def test_gui_tabs_logic_selftest():
    import gui_tabs
    gui_tabs._selftest()

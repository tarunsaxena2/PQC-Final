"""Harness, workbook merge, test table and diagrams (Week 3 final tools)."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("openpyxl")
pytest.importorskip("matplotlib")
pytest.importorskip("psutil")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import harness as H  # noqa: E402
import make_diagrams as D  # noqa: E402
import make_test_table as T  # noqa: E402
import merge_final_results as M  # noqa: E402
from key_layer import benchlib as B  # noqa: E402

META = {k: "x" for k in B.META_KEYS}
META.update(cores_physical=8, cores_logical=12, ram_gib=16, liboqs=True, dry_run=False, python="3.14.5")
KEX = [{"scheme": "ML-KEM-768", "backend": "liboqs", "total_ms": 0.6, "wire_bytes": 2272}]
PIPE = [{"scheme": "PQC (ML-KEM-768)", "payload_bytes": 1024, "t_total_ms": 130.0}]
QBER = [{"qber_pct": 0.0, "success_rate": 1.0}, {"qber_pct": 11.0, "success_rate": 0.9}]


@pytest.fixture()
def fake_root(tmp_path, monkeypatch):
    d = tmp_path / "results" / "vaibhav"
    d.mkdir(parents=True)
    for name, body in (("e1_t_1.json", {"kex": KEX}), ("e2_t_1.json", {"pipeline": PIPE, "pipeline_raw": []}),
                       ("e4_t_1.json", {"qber": QBER})):
        (d / name).write_text(json.dumps({"meta": dict(META), **body}), encoding="utf-8")
    monkeypatch.setattr(M, "ROOT", tmp_path)
    return tmp_path


def test_harness_arguments():
    assert H.parse_only("e1, E2,e4") == ["E1", "E2", "E4"]
    with pytest.raises(SystemExit):
        H.parse_only("E1,E99")

    class A:
        backend, dry_run, trials, machine, force = "liboqs", True, 0, "m", False
    cmd = H.command_for("E1", A)
    assert "--backends" in cmd and "liboqs" in cmd and "--dry-run" in cmd and "--machine" in cmd
    assert H.command_for("E4", A)[1].endswith("e4_qber_sweep.py")
    assert H.main(["--list"]) == 0
    with pytest.raises(SystemExit):
        H.main(["--merge", "--dry-run"])


def test_merge_builds_workbook_and_json(fake_root):
    (fake_root / "results").mkdir(exist_ok=True)
    csvp = fake_root / "results" / "week3" / "yatharth"
    csvp.mkdir(parents=True)
    (csvp / "e5_summary.csv").write_text("clip,psnr\nspeech1,90.5\n", encoding="utf-8")
    merged = M.build()
    assert merged["external"]["E5_Imperceptibility"] == [{"clip": "speech1", "psnr": 90.5}]
    assert [s["sheet"] for s in merged["sources"]][:3] == ["KeyExchange", "Pipeline", "QBER_Sweep"]
    out = fake_root / "results" / "final_results.xlsx"
    M.write_xlsx(merged, out)
    import openpyxl
    wb = openpyxl.load_workbook(out)
    assert {"Summary", "KeyExchange", "Pipeline", "QBER_Sweep", "E5_Imperceptibility"} <= set(wb.sheetnames)
    assert wb["KeyExchange"]["A2"].value == "ML-KEM-768"


def test_merge_refuses_dry_runs_and_secrets(fake_root):
    p = fake_root / "results" / "vaibhav" / "e1_t_1.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["meta"]["dry_run"] = True
    p.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(SystemExit):
        M.build()
    d["meta"]["dry_run"] = False
    d["kex"][0]["dk"] = "abc"
    p.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ValueError):
        M.build()


def test_merge_warns_when_runs_differ(fake_root):
    p = fake_root / "results" / "vaibhav" / "e4_t_1.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["meta"]["python"] = "3.13.0"
    p.write_text(json.dumps(d), encoding="utf-8")
    assert any("python" in w for w in M.build()["warnings"])


JUNIT = """<testsuites><testsuite>
<testcase classname="tests.test_t1_key_agreement" name="a"/><testcase classname="tests.test_t1_key_agreement" name="b"/>
<testcase classname="tests.test_t16_bb84" name="a"><failure message="x"/></testcase>
<testcase classname="tests.test_t14_header" name="a"><skipped type="pytest.skip" message="s"/></testcase>
<testcase classname="tests.test_facade_real" name="a"/>
</testsuite></testsuites>"""


def test_test_table_statuses(tmp_path):
    p = tmp_path / "j.xml"
    p.write_text(JUNIT, encoding="utf-8")
    text = T.table(T.parse(p))
    row = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| T")}
    assert "2 of 2" in row["T1"] and "PASS" in row["T1"]
    assert "FAIL" in row["T16"]
    assert "NO AUTOMATED TEST" in row["T3"]
    assert "manual" in row["T15"]
    assert "PASS" in row["T11"]                         # facade tests count for T11


def test_diagrams_are_written(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "FIGS", tmp_path)
    for p in (D.fig_key_hierarchy(), D.fig_authentication()):
        assert p.exists() and p.stat().st_size > 20000

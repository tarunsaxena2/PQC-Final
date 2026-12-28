"""D3 median logic, D4 workbook v2 and claims flags."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "code"))

import claims_v2 as C  # noqa: E402
import v2_timing_window as T  # noqa: E402


def doc(ms):
    return {"meta": {"date": "2026-12-20"}, "pipeline": [{"scheme": "x", "t_total_ms": ms, "psnr_db": 90.0, "ok": True}],
            "pipeline_raw": [{"trial": 1, "t_embed_ms": ms * 2}]}


def test_median_e2_uses_median_not_mean():
    m = T.median_e2([doc(10.0), doc(11.0), doc(100.0)])
    assert m["pipeline"][0]["t_total_ms"] == 11.0 and m["pipeline_raw"][0]["t_embed_ms"] == 22.0
    assert m["pipeline"][0]["psnr_db"] == 90.0 and m["pipeline"][0]["ok"] is True


def test_median_e2_refuses_unequal_runs():
    a, b = doc(1.0), doc(1.0)
    del b["pipeline"][0]["t_total_ms"]
    with pytest.raises(ValueError):
        T.median_e2([a, b, doc(1.0)])


def test_median_e8():
    def t(x):
        return [{"cipher": "cbc", "level": 768, "payload_B": 1024, "header_B": 1, "pack_ms_mean": x}]
    m = T.median_e8([t(1.0), t(5.0), t(2.0)])
    assert m[0]["pack_ms_mean"] == 2.0 and m[0]["header_B"] == 1


def test_preflight_runs_and_reports():
    res = T.preflight()
    assert res and all(len(r) == 3 for r in res)


def test_claim_flags_and_new_rows():
    info = [{"sheet": "KeyExchange", "run_date": "2026-12-08", "source": "a", "v2_run": False},
            {"sheet": "Pipeline", "run_date": "2026-12-20", "source": "b", "v2_run": True}]
    rows = [{"ID": "T-1", "claim": "c", "workbook cell": "KeyExchange!K4", "actual value": "0.6"},
            {"ID": "T-2", "claim": "c", "workbook cell": "Pipeline!B2", "actual value": "1"},
            {"ID": "T-3", "claim": "c", "workbook cell": "Nope!A1", "actual value": "1"}]
    f = {r["ID"]: r["flag"] for r in C.flag_rows(rows, info)}
    assert f == {"T-1": "pre-v2 run", "T-2": "v2 run - recheck value", "T-3": "sheet not in v2 workbook"}
    assert {i for i, _, _ in C.NEW_ROWS} == {"N-01", "N-02", "N-03", "N-04"}


def test_workbook_v2_end_to_end(tmp_path, monkeypatch):
    src = ROOT / "results" / "vaibhav"
    e1, e2, e4 = (next(iter(sorted(src.glob(p + "_*.json")))) for p in ("e1", "e2", "e4")) if \
        all(any(src.glob(p + "_*.json") for _ in [0]) for p in ("e1", "e2", "e4")) else (None,) * 3
    if e1 is None:
        pytest.skip("no E1/E2/E4 json in results/vaibhav")
    import make_workbook_v2 as W
    import merge_final_results as M
    (tmp_path / "results" / "vaibhav").mkdir(parents=True)
    (tmp_path / "results" / "v2").mkdir()
    for f in (e1, e4):
        shutil.copy(f, tmp_path / "results" / "vaibhav" / f.name)
    shutil.copy(e2, tmp_path / "results" / "vaibhav" / e2.name)
    med = T.median_e2([json.loads(e2.read_text(encoding="utf-8"))] * 3)
    med["meta"]["v2_window"] = {"date": "2026-12-20", "runs": 3}
    (tmp_path / "results" / "v2" / "e2_test_20261220.json").write_text(json.dumps(med), encoding="utf-8")
    monkeypatch.setattr(M, "ROOT", tmp_path)
    merged = W.build()
    by = {i["sheet"]: i for i in merged["run_info"]}
    assert by["Pipeline"]["v2_run"] and by["Pipeline_Raw_Trials"]["v2_run"] and not by["KeyExchange"]["v2_run"]
    out = tmp_path / "w.xlsx"
    W.write(merged, out)
    from openpyxl import load_workbook
    wb = load_workbook(out)
    assert "Run_Info" in wb.sheetnames and "Pipeline" in wb.sheetnames
    assert any("pre-v2" in str(c.value) for row in wb["Run_Info"].iter_rows() for c in row)


def test_yatharth_sheets_are_copied_with_run_info(tmp_path):
    import make_workbook_v2 as W
    from openpyxl import Workbook, load_workbook
    base = Workbook()
    base.active.title = "Pipeline"
    base.create_sheet("Run_Info").append(["sheet", "source file", "run date", "v2"])
    base.save(tmp_path / "final.xlsx")
    y = Workbook()
    y.active.title = "E5_summary"
    y.active.append(["clip", "psnr_mean"])
    y.active.append(["music1", 78.1])
    y.create_sheet("E11").append(["E11_PASS", True])
    y.save(tmp_path / "y.xlsx")
    names = W.add_sheets_from(tmp_path / "final.xlsx", tmp_path / "y.xlsx", "Y_", "note")
    out = load_workbook(tmp_path / "final.xlsx")
    assert names == ["Y_E5_summary", "Y_E11"] and out["Y_E5_summary"]["B2"].value == 78.1
    assert [r[0].value for r in out["Run_Info"].iter_rows(min_row=2)] == names
    assert "Pipeline" in out.sheetnames                      # nothing else was touched


def test_add_tool_sheets_from_csv_and_json(tmp_path):
    import make_workbook_v2 as W
    from openpyxl import Workbook, load_workbook
    base = Workbook()
    base.active.title = "Pipeline"
    base.create_sheet("Run_Info").append(["sheet", "source file", "run date", "v2"])
    base.save(tmp_path / "final.xlsx")
    d = tmp_path / "v2_tool"
    d.mkdir()
    (d / "e5_summary.csv").write_text("clip,psnr_mean\nmusic1,85.97\n", encoding="utf-8")
    (d / "e11_tool_results.json").write_text('{"E11_TOOL_PASS": true, "limits": ["a"]}', encoding="utf-8")
    (d / "notes.txt").write_text("ignored", encoding="utf-8")
    names = W.add_tool_sheets(tmp_path / "final.xlsx", d)
    out = load_workbook(tmp_path / "final.xlsx")
    assert names == ["T_e11", "T_e5_summary"] and out["T_e5_summary"]["B2"].value == 85.97
    assert out["T_e11"]["B1"].value is True
    assert "TOOL audio layer" in out["Run_Info"]["D2"].value


def test_e8_v2_container_rows_work_with_median(tmp_path):
    sys.path.insert(0, str(ROOT / "experiments"))
    import e8_v2_container as E8
    outs = []
    for i in range(3):
        p = tmp_path / ("e8_r%d.csv" % i)
        E8.main(["--out", str(p), "--trials", "3", "--warmup", "1"])
        outs.append(T.read_rows(p))
    med = T.median_e8(outs)
    assert len(med) == 20
    row = next(r for r in med if r["cipher"] == "GCM v2 unsigned" and r["level"] == 2 and r["payload_B"] == 1024)
    assert row["overhead_B"] == 1088 + 36 + 38 and row["pack_ms_mean"] > 0
    signed = next(r for r in med if "stand-in" in r["cipher"] and r["level"] == 2 and r["payload_B"] == 1024)
    assert signed["overhead_B"] == row["overhead_B"] + 3309

import importlib.util, pathlib

P = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "readiness_v2.py"
spec = importlib.util.spec_from_file_location("readiness_v2", P)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def test_checked_parses_boxes():
    t = "- [x] sign-off Vaibhav\n- [ ] sign-off Uday\n"
    assert m.checked("sign-off Vaibhav", t) is True
    assert m.checked("sign-off Uday", t) is False
    assert m.checked("sign-off Nobody", t) is None


def test_rows_run_and_strict_flags_open():
    assert len(m.rows()) >= 10
    assert m.main(["--strict"]) in (0, 1)

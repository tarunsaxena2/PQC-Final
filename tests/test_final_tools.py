"""Snippet extractor, requirements freezer and the final package check."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract_snippets as S  # noqa: E402
import final_check as FC  # noqa: E402
import freeze_requirements as R  # noqa: E402


def test_snippets_copy_real_functions_and_constants(tmp_path):
    f = tmp_path / "m.py"
    f.write_text("INFO = b'x'\n\ndef a(x):\n    '''doc'''\n    return x + 1\n\ndef b():\n    return 2\n", encoding="utf-8")
    parts = S.source_of(f, ["INFO", "a"])
    assert parts[0] == "INFO = b'x'" and parts[1].startswith("def a(x):") and "return x + 1" in parts[1]
    with pytest.raises(SystemExit):
        S.source_of(f, ["missing"])


def test_every_configured_snippet_exists_in_the_code():
    for name, parts in S.SNIPPETS.items():
        for rel, names in parts:
            assert (S.ROOT / rel).is_file(), rel
            assert len(S.source_of(S.ROOT / rel, names)) == len(names)


def test_requirements_are_pinned_and_rendered():
    lines, missing = R.pinned()
    assert all("==" in l for l in lines)
    text = R.render(["numpy==1.0"])
    assert text.startswith("# Python") and "numpy==1.0" in text


def make_repo(tmp_path):
    def g(*a):
        subprocess.run(["git", *a], cwd=tmp_path, capture_output=True, check=True)
    g("init", "-q")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    return g


def test_final_check_flags_secrets_markers_and_unpinned(tmp_path):
    g = make_repo(tmp_path)
    (tmp_path / "requirements.txt").write_text("numpy\n", encoding="utf-8")
    (tmp_path / "receiver.dk.enc").write_bytes(b"x")
    (tmp_path / "a.py").write_bytes(b"\xef\xbb\xbfprint(1)\n")
    (tmp_path / "c.txt").write_text("<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> m\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-qm", "x")
    res = {n: s for n, s, _ in FC.run_checks(tmp_path)}
    assert res["requirements.txt pinned"] == "FAIL"
    assert res["no keys, venv or caches tracked by git"] == "FAIL"
    assert res["no merge-conflict markers"] == "FAIL"
    assert res["no byte-order mark in .py / .bat files"] == "WARN"
    assert res["README.md present"] == "FAIL" and res["results workbook and JSON"] == "FAIL"


def test_final_check_passes_a_clean_minimal_repo(tmp_path):
    g = make_repo(tmp_path)
    (tmp_path / "requirements.txt").write_text("# c\nnumpy==1.0\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x" * 600, encoding="utf-8")
    g("add", ".")
    g("commit", "-qm", "x")
    res = {n: s for n, s, _ in FC.run_checks(tmp_path)}
    assert res["requirements.txt pinned"] == "PASS" and res["README.md present"] == "PASS"
    assert res["no keys, venv or caches tracked by git"] == "PASS" and res["no merge-conflict markers"] == "PASS"
    assert res["working tree committed"] == "PASS"


def test_local_output_folders_warn_but_do_not_fail(tmp_path):
    g = make_repo(tmp_path)
    (tmp_path / "requirements.txt").write_text("numpy==1.0\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x" * 600, encoding="utf-8")
    (tmp_path / "references_local" / "pdfs").mkdir(parents=True)
    (tmp_path / "references_local" / "pdfs" / "a.pdf").write_bytes(b"%PDF")
    (tmp_path / "audio" / "demo_out").mkdir(parents=True)
    (tmp_path / "audio" / "demo_out" / "s.wav").write_bytes(b"RIFF")
    g("add", ".")
    g("commit", "-qm", "x")
    res = {n: s for n, s, _ in FC.run_checks(tmp_path)}
    assert res["no keys, venv or caches tracked by git"] == "PASS"
    assert res["no local output folders tracked"] == "WARN"

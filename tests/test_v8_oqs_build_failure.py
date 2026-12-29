"""liboqs-python calls SystemExit(1) when the liboqs C library cannot be built (no MSVC / CMake). The key layer must treat that as
'liboqs is not available': the pure-Python back-end keeps working, liboqs tests skip, and nothing exits or retries the build.
Reported by Uday (pytest crashed at collection with 'no tests ran')."""
import os
import subprocess
import sys
import textwrap
from pathlib import Path

CODE = Path(__file__).resolve().parents[1] / "code"


def _run(tmp_path, body):
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "oqs.py").write_text("raise SystemExit(1)\n", encoding="utf-8")       # what liboqs-python does when the build fails
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(fake), str(CODE)]))
    return subprocess.run([sys.executable, "-c", textwrap.dedent(body)], capture_output=True, text=True, env=env, timeout=120)


def test_selector_reports_liboqs_unavailable_and_keeps_pure_python(tmp_path):
    r = _run(tmp_path, """
        from key_layer.selector import available_backends, select_backend
        from key_layer import KeyLayerError
        names = list(available_backends())
        assert "liboqs" not in names and "pure-python" in names, names
        try:                                          # v9 F-13: no silent fallback
            select_backend("auto", 768)
        except KeyLayerError:
            pass
        else:
            raise AssertionError("auto fell back")
        assert select_backend("pure-python", 768).name == "pure-python"
        try:
            select_backend("liboqs", 768)
        except KeyLayerError as exc:
            assert "not available" in str(exc)
        else:
            raise AssertionError("liboqs must be reported as unavailable")
        print("OK")
    """)
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr[-800:]


def test_signing_and_sender_auth_report_unavailable(tmp_path):
    r = _run(tmp_path, """
        from key_layer import sender_auth, signing
        assert sender_auth.available() is False and signing.available() is False
        try:
            sender_auth.generate_sender_keys(r"%s", "a long passphrase")
        except sender_auth.SenderAuthError as exc:
            assert "not available" in str(exc)
        else:
            raise AssertionError("must fail cleanly")
        print("OK")
    """ % str(tmp_path / "k").replace("\\", "\\\\"))
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr[-800:]


def test_benchmark_modules_import_without_exiting(tmp_path):
    r = _run(tmp_path, """
        import pqc_stego_benchmark as B
        assert B.HAVE_OQS is False
        from key_layer import benchlib
        meta = benchlib.collect_meta("all", True)
        assert meta["liboqs"] in (False, None)
        print("OK")
    """)
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr[-800:]


def test_failed_import_is_remembered_not_retried(tmp_path):
    fake = tmp_path / "fake"
    fake.mkdir()
    counter = tmp_path / "count.txt"
    (fake / "oqs.py").write_text("import os\nopen(os.environ['OQS_COUNT'], 'a').write('x')\nraise SystemExit(1)\n", encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(fake), str(CODE)]), OQS_COUNT=str(counter))
    body = """
        from key_layer.oqs_probe import load_oqs
        msgs = set()
        for _ in range(3):
            try:
                load_oqs()
            except ImportError as exc:
                msgs.add(str(exc))
        assert len(msgs) == 1, msgs
        msg = msgs.pop()
        assert "SystemExit" in msg and "Build Tools" in msg, msg
        print("OK")
    """
    r = subprocess.run([sys.executable, "-c", textwrap.dedent(body)], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr[-800:]
    assert counter.read_text() == "x"                      # the failing import ran once, not three times

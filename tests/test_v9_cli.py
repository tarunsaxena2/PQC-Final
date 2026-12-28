"""Week 6 (v9) D2: CLI defaults and safety (F-03, F-14c, F-18). No liboqs needed."""
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE))

import tool_cli_v2 as CLI  # noqa: E402


def _container(argv):
    return CLI.build_parser().parse_args(argv).container


def test_default_container_is_v2():
    assert _container(["backends"]) == "v2"


def test_container_accepted_before_and_after_subcommand():
    assert _container(["--container", "v1", "backends"]) == "v1"
    assert _container(["backends", "--container", "v1"]) == "v1"


def test_mock_needs_v1(capsys):
    assert CLI.main(["--mock", "backends"]) == 2
    assert "--container v1" in capsys.readouterr().err


def test_existing_output_is_kept(tmp_path, capsys):
    for name in ("c.wav", "m.txt", "r.ek", "s.wav"):
        (tmp_path / name).write_bytes(b"old")
    assert CLI.main(["hide", "--carrier", str(tmp_path / "c.wav"), "--file", str(tmp_path / "m.txt"),
                     "--ek", str(tmp_path / "r.ek"), "--out", str(tmp_path / "s.wav")]) == 2
    assert "--force" in capsys.readouterr().err
    assert (tmp_path / "s.wav").read_bytes() == b"old"

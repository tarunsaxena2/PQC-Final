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
                     "--ek", str(tmp_path / "r.ek"), "--out", str(tmp_path / "s.wav"), "--sign", "x.sk"]) == 2
    assert "--force" in capsys.readouterr().err
    assert (tmp_path / "s.wav").read_bytes() == b"old"


def _files(d, *names):
    for name in names:
        (d / name).write_bytes(b"x")
    return [str(d / n) for n in names]


def test_v2_hide_needs_sign(tmp_path, capsys):
    c, m, ek = _files(tmp_path, "c.wav", "m.txt", "r.ek")
    assert CLI.main(["hide", "--carrier", c, "--file", m, "--ek", ek]) == 2
    assert "--sign" in capsys.readouterr().err


def test_v2_extract_needs_pinned_sender(tmp_path, capsys):
    s, dk = _files(tmp_path, "s.wav", "r.dk")
    assert CLI.main(["extract", "--stego", s, "--dk", dk]) == 2
    assert "--pin-store" in capsys.readouterr().err


def test_v1_only_flag_rejected_in_v2(tmp_path, capsys):
    c, m, ek = _files(tmp_path, "c.wav", "m.txt", "r.ek")
    assert CLI.main(["hide", "--carrier", c, "--file", m, "--ek", ek, "--gcm"]) == 2
    assert "--container v1" in capsys.readouterr().err

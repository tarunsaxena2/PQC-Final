"""Week 6 (v9) F-02: the tool reads WAV files through load_wav and answers a bad one with exit 6."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

import tool_cli_v2 as CLI  # noqa: E402


@pytest.mark.parametrize("kind", ["garbage", "rate"])
def test_bad_carrier_exits_6(tmp_path, capsys, kind):
    c = tmp_path / "c.wav"
    if kind == "garbage":
        c.write_bytes(b"RIFF" + b"\xff" * 100)
    else:
        wavfile.write(str(c), 16000, np.zeros(16000, dtype=np.int16))
    assert CLI.main(["capacity", "--carrier", str(c)]) == 6
    assert "carrier rejected" in capsys.readouterr().err


def test_v2_selftest_runs_with_the_checked_loader():
    """The README's installation check: its own carrier must pass load_wav."""
    from key_layer import signing as SIGN
    if not SIGN.available():
        pytest.skip("needs liboqs with ML-DSA-65")
    with pytest.raises(SystemExit) as done:          # cmd_selftest exits with the child's return code
        CLI.main(["selftest"])
    assert done.value.code == 0

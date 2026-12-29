"""The automatic GUI screenshot tool produces four tab images and the combined figure."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("container_header")
tk = pytest.importorskip("tkinter")
PIL = pytest.importorskip("PIL")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import gui_screenshots as S  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402


@pytest.mark.skipif(not SIGN.available(), reason="needs liboqs with ML-DSA-65")
def test_screenshots_are_taken_without_input(tmp_path):
    try:
        files = S.capture_all(tmp_path, with_benchmark=False, backend="pure-python")
    except tk.TclError:
        pytest.skip("no display available for Tk")
    except OSError as exc:
        pytest.skip(f"screen capture not available here: {exc}")
    assert [f.name for f in files] == ["gui_keygen.png", "gui_hide.png", "gui_extract.png", "gui_benchmark.png",
                                       "gui_four_tabs.png"]
    from PIL import Image
    for f in files:
        assert f.exists() and f.stat().st_size > 3000
    one, four = Image.open(files[0]), Image.open(files[4])
    assert four.width > one.width and four.height > one.height

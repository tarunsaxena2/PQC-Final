"""The dashboard Overview page runs without an exception (Streamlit AppTest)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "dashboard" / "stego_app.py")


def test_pages_list_is_the_final_dashboard():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert list(at.radio[0].options) == ["Overview", "System", "Hide", "Decrypt and measure",
                                         "Compare 3 audios", "Results", "Status and docs"]


def test_overview_page_lists_functions_and_status():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.radio[0].set_value("Overview").run()
    assert not at.exception, [e.value for e in at.exception]
    heads = [s.value for s in at.subheader]
    assert "All functions" in heads and "This computer" in heads
    assert len(at.table) >= 1

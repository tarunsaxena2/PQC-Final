"""Every page of the final dashboard runs, and the v2 page really hides, extracts, signs and refuses attacks."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "dashboard" / "stego_app.py")


def go(page, timeout=180):
    at = AppTest.from_file(APP, default_timeout=timeout).run()
    at.radio[0].set_value(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


@pytest.mark.parametrize("page", ["Overview", "System", "Hide", "Decrypt and measure",
                                  "Compare 3 audios", "Results", "Status and docs"])
def test_every_page_runs(page):
    go(page)


def test_hide_key_trace_view_runs():
    at = go("Hide")
    at.radio(key="hide_view").set_value(at.radio(key="hide_view").options[1]).run()
    assert not at.exception, [e.value for e in at.exception]


def test_system_page_lists_backends_and_runs_live_test():
    at = go("System")
    heads = [s.value for s in at.subheader]
    assert "ML-KEM back-ends" in heads and "Live ML-KEM test" in heads and "Python packages" in heads
    btn = [b for b in at.button if b.label == "Run test"]
    if btn:                                        # only when some back-end works on this machine
        btn[0].click().run()
        assert not at.exception, [e.value for e in at.exception]


def test_results_page_keeps_reference_and_tool_apart():
    at = go("Results")
    assert len(at.tabs) == 6
    text = " ".join(w.value for w in at.warning) + " ".join(s.value for s in at.success)
    assert "older container format" in text and "Reference layer" in text


def test_status_page_has_readiness_table():
    at = go("Status and docs")
    assert len(at.dataframe) >= 1


def test_v2_page_end_to_end_with_signature_ecc_and_attacks():
    pytest.importorskip("oqs")
    at = go("Hide")
    at.checkbox(key="v2_ct").set_value(True)
    at.run()
    at.text_input(key="v2_pass").set_value("receiver-pass-123")
    at.text_input(key="v2_spass").set_value("sender-pass-12345")
    at.run()
    at.button(key="v2_go").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert any("equals the original" in s.value and "valid" in s.value for s in at.success)
    [b for b in at.button if b.label == "Run attack tests"][0].click().run()
    assert any("attack tests behaved as expected" in s.value for s in at.success), at.dataframe[-1].value.to_string()


@pytest.mark.parametrize("level,mode", [(768, "hybrid-x25519"), (768, "hybrid-qkdsim"), (512, "pqc"), (1024, "pqc")])
def test_v2_page_modes_signed(level, mode):
    pytest.importorskip("oqs")
    at = go("Hide")
    at.selectbox(key="v2_level").set_value(level).run()
    at.selectbox(key="v2_mode").set_value(mode).run()
    at.text_input(key="v2_pass").set_value("receiver-pass-123").run()
    at.text_input(key="v2_spass").set_value("sender-pass-12345").run()
    at.button(key="v2_go").click().run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert any("equals the original" in s.value for s in at.success)
    [b for b in at.button if b.label == "Run attack tests"][0].click().run()
    assert any("behaved as expected" in s.value for s in at.success), at.dataframe[-1].value.to_string()


@pytest.mark.parametrize("backend", ["liboqs", "openssl", "pure-python"])
def test_hide_page_offers_techniques_and_uses_the_chosen_one(backend):
    pytest.importorskip("oqs")
    at = go("Hide")
    labels = {"liboqs": "liboqs (headline result)", "openssl": "OpenSSL (NOT the liboqs result)",
              "pure-python": "pure Python (NOT the liboqs result)"}
    opts = list(at.selectbox(key="v2_backend").options)
    assert labels["liboqs"] in opts
    if labels[backend] not in opts:
        pytest.skip("%s not available here" % backend)
    at.selectbox(key="v2_backend").set_value(backend).run()
    at.text_input(key="v2_pass").set_value("receiver-pass-123").run()
    at.text_input(key="v2_spass").set_value("sender-pass-12345").run()
    at.button(key="v2_go").click().run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert any("equals the original" in s.value for s in at.success)
    assert (backend == "liboqs") == (not any("not liboqs" in w.value.lower() for w in at.warning))


def test_old_hide_page_also_offers_techniques():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
    from key_layer import signing as SIGN
    if not SIGN.available():
        pytest.skip("needs liboqs")
    at = go("Hide")
    at.radio(key="hide_view").set_value(at.radio(key="hide_view").options[1]).run()
    assert "liboqs (headline result)" in list(at.sidebar.selectbox(key="v1_backend").options)


def test_system_page_mldsa_button():
    pytest.importorskip("oqs")
    at = go("System")
    btn = [b for b in at.button if b.label == "Sign and verify a test message"]
    if not btn:
        pytest.skip("ML-DSA-65 not available")
    btn[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Signed in" in s.value for s in at.success)

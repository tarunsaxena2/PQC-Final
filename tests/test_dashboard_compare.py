"""Original vs stego comparison: the numbers are computed (checked against independent formulas) and the page runs."""
import io
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dashboard"))
sys.path.insert(0, str(ROOT / "code"))
import compare as C  # type: ignore # noqa: E402


def wav(x, rate=16000):
    b = io.BytesIO()
    wavfile.write(b, rate, x)
    return b.getvalue()


def clip(n=16000 * 3, seed=1):
    t = np.arange(n)
    return (6000 * np.sin(t / 7.0) + np.random.default_rng(seed).normal(0, 300, n)).astype(np.int16)


def get(rows, name):
    return next(r[2] for r in rows if r[1] == name)


def test_identical_files_have_no_change():
    x = clip()
    rows = C.parameters(x, x.copy(), 16000)
    assert get(rows, "Changed samples") == 0
    assert get(rows, "MSE") == 0.0
    assert get(rows, "PSNR") == float("inf")
    assert get(rows, "SSIM") == pytest.approx(1.0)
    assert get(rows, "Log spectral distance") == pytest.approx(0.0, abs=1e-6)


def test_numbers_match_independent_formulas():
    x = clip()
    y = x.copy().astype(np.int32)
    y[::3] += 1                                   # every third sample changed by one level
    y = y.astype(np.int16)
    rows = C.parameters(x, y, 16000)
    d = y.astype(np.float64) - x.astype(np.float64)
    assert get(rows, "Changed samples") == int(np.count_nonzero(d))
    assert get(rows, "Changed samples (percent)") == pytest.approx(100.0 * np.count_nonzero(d) / len(x))
    assert get(rows, "MSE") == pytest.approx(np.mean(d ** 2))
    assert get(rows, "PSNR") == pytest.approx(10 * np.log10(32767.0 ** 2 / np.mean(d ** 2)))
    assert get(rows, "SNR") == pytest.approx(10 * np.log10(np.sum(x.astype(np.float64) ** 2) / np.sum(d ** 2)))
    assert get(rows, "Largest change") == 1
    assert get(rows, "Log spectral distance") > 0


def test_more_change_gives_worse_snr():
    x = clip()
    small = (x.astype(np.int32) + np.random.default_rng(2).integers(-1, 2, x.size)).astype(np.int16)
    big = (x.astype(np.int32) + np.random.default_rng(2).integers(-50, 51, x.size)).astype(np.int16)
    assert get(C.parameters(x, small, 16000), "SNR") > get(C.parameters(x, big, 16000), "SNR")


def test_input_checks():
    x = clip()
    with pytest.raises(C.CompareError, match="not mono"):
        C.read_wav_bytes(wav(np.stack([x, x], axis=1)), "the original")
    with pytest.raises(C.CompareError, match="16-bit"):
        C.read_wav_bytes(wav(x.astype(np.float32)), "the original")
    with pytest.raises(C.CompareError, match="readable"):
        C.read_wav_bytes(b"not a wav", "the stego file")
    with pytest.raises(C.CompareError, match="sample rates differ"):
        C.align(16000, x, 8000, x)
    a, b, note = C.align(16000, x, 16000, x[:-100])
    assert len(a) == len(b) == len(x) - 100 and "lengths differ" in note


def test_csv_has_every_row():
    x = clip()
    rows = C.parameters(x, x.copy(), 16000)
    assert len(C.rows_csv(rows).decode().strip().splitlines()) == len(rows) + 1


def test_properties_are_computed():
    x = clip()
    p = {n: v for n, v, u in C.properties(x, 16000, 1234)}
    assert p["Duration"] == pytest.approx(len(x) / 16000) and p["Samples"] == len(x) and p["File size"] == 1234
    assert p["RMS level"] == pytest.approx(20 * np.log10(np.sqrt(np.mean(x.astype(float) ** 2)) / 32767.0))
    assert 0 < p["Spectral centroid"] < 8000
    assert C.is_wav(wav(x)) and not C.is_wav(b"hello world, not wav")


def _hide_audio(tmp_path, secret):
    import pipeline as P # type: ignore
    from scipy.io import wavfile as wf
    wf.write(str(tmp_path / "c.wav"), 44100, clip(44100 * 40))
    run = P.run_hide(tmp_path / "c.wav", secret, tmp_path / "w", "passphrase-1")
    run["cover_bytes"] = run["carrier"].read_bytes()
    return run


def _open_compare(run):
    from streamlit.testing.v1 import AppTest # type: ignore
    at = AppTest.from_file(str(ROOT / "dashboard" / "stego_app.py"), default_timeout=240)
    at.session_state["run"] = run
    at.run()
    at.radio[0].set_value("Compare 3 audios").run()
    assert not at.exception, [e.value for e in at.exception]
    at.text_input(key="cmp_pw").set_value("passphrase-1").run()
    [b for b in at.button if b.label == "Decrypt and compare"][0].click().run()
    return at


def test_three_audio_page_with_hidden_audio(tmp_path):
    pytest.importorskip("streamlit")
    import compare_ui as CU # type: ignore
    secret = CU._demo_wav(0.5)
    run = _hide_audio(tmp_path, secret)
    assert run["message"] == secret
    at = _open_compare(run)
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    shown = " ".join(s.value for s in at.success)
    assert "IDENTICAL" in shown                      # recovered audio equals the secret audio, bit for bit
    tables = [t.value for t in at.table]
    props = [t for t in tables if "Property" in t.columns][-1]
    assert list(props.columns[1:]) == list(CU.NAMES)
    assert float(props[props["Property"].str.startswith("Sample rate")].iloc[0][CU.NAMES[2]].replace(",", "")) == 8000
    assert any("Parameter" in t.columns and "Changed samples" in set(t["Parameter"]) for t in tables)
    # wrong passphrase: refused
    at.text_input(key="cmp_pw").set_value("wrong-pass-1").run()
    [b for b in at.button if b.label == "Decrypt and compare"][0].click().run()
    assert any("Decryption failed" in e.value for e in at.error)


def test_three_audio_page_when_hidden_data_is_not_audio(tmp_path):
    pytest.importorskip("streamlit")
    run = _hide_audio(tmp_path, "just a text message")
    at = _open_compare(run)
    assert not at.exception, [e.value for e in at.exception]
    assert any("not an audio file" in w.value for w in at.warning)
    assert at.text_area[-1].value == "just a text message"


def test_pdf_report_builds():
    pytest.importorskip("streamlit")
    import compare_ui as CU # type: ignore
    x = clip()
    y = (x.astype(np.int32) + np.random.default_rng(3).integers(-1, 2, x.size)).astype(np.int16)
    rows = C.parameters(x, y, 16000)
    props = [(n, C.properties(c, 16000, 10)) for n, c in zip(CU.NAMES, (x, y, y))]
    pdf = CU.build_pdf([("Recovered bytes", "5")], rows, rows, props, x, y, 16000)
    assert pdf.startswith(b"%PDF") and len(pdf) > 5000

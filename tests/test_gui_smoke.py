"""T12: GUI smoke test (keygen, hide, extract, benchmark tab). Skipped where no display is available."""
import sys
import time
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("container_header")
tk = pytest.importorskip("tkinter")
from scipy.io import wavfile  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import gui_real as G  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402

PW = "gui-test-passphrase"


@pytest.fixture()
def app(tmp_path):
    try:
        a = G.App(interactive=False)
    except tk.TclError:
        pytest.skip("no display available for Tk")
    a.v["backend"].set("pure-python")
    a.refresh_banner()                      # the dropdown event does this for a person; a test must call it
    yield a
    a.destroy()


@pytest.fixture()
def files(tmp_path):
    wavfile.write(str(tmp_path / "c.wav"), 44100, np.random.default_rng(2).normal(0, 1500, 45 * 44100).astype(np.int16))
    (tmp_path / "m.txt").write_bytes(b"gui secret " * 40)
    from key_layer.stego_key import write_stego_key
    write_stego_key(tmp_path / "pair.key")
    return tmp_path


def test_four_tabs_and_banner(app):
    assert list(app.tabs) == ["Keygen", "Hide", "Extract", "Benchmark"]
    assert "back-end" in app.v["banner"].get() and "pure-python" in app.v["banner"].get()


@pytest.mark.skipif(not SIGN.available(), reason="needs liboqs with ML-DSA-65")
def test_keygen_hide_extract_through_the_gui(app, files):
    app.v["kg_out"].set(str(files / "k"))
    app.v["kg_pass"].set(PW)
    app.v["kg_pass2"].set(PW)
    app.run_keygen()
    assert app.v["status"].get().startswith("OK") and app.v["kg_pass"].get() == ""        # passphrase cleared
    app.v["sk_pass"].set(PW)
    app.v["sk_pass2"].set(PW)
    app.run_sign_keygen()
    app.v["pin_store"].set(str(files / "pins.json"))
    app.v["pin_fp"].set(app.log.get("1.0", "end").split("in person): ")[1].split()[0])
    app.run_pin()
    assert app.v["status"].get().startswith("OK")
    rid = G.F.sign_keygen_info(str(files / "k"), PW, "rid")               # v9 F-04: verified receiver key
    G.F.pin_add(str(files / "rpins.json"), "bob", rid["vk_path"], rid["fingerprint"])
    G.F.sign_ek(app.v["hy_ek"].get(), rid["sk_path"], PW)
    app.v["hy_rpins"].set(str(files / "rpins.json"))
    app.v["hy_receiver"].set("bob")
    app.v["hy_signpass"].set(PW)
    app.v["stego_key"].set(str(files / "pair.key"))
    app.v["hy_carrier"].set(str(files / "c.wav"))
    app.v["hy_file"].set(str(files / "m.txt"))
    app.v["hy_out"].set(str(files / "s.wav"))
    app.show_capacity()
    room = G.F.max_payload_bytes(files / "c.wav", 768, "hybrid-x25519", signed=True, stego_key=bytes(32))
    assert str(room) in app.v["info"].get()
    app.run_hide()
    assert app.v["status"].get().startswith("OK") and (files / "s.wav").exists()
    app.v["ex_out"].set(str(files / "o.txt"))
    app.v["ex_pass"].set("not the passphrase")
    app.run_extract()
    assert app.v["status"].get().startswith("Error") and "Wrong passphrase" in app.v["status"].get()
    assert not (files / "o.txt").exists() and app.v["ex_pass"].get() == ""
    app.v["ex_pass"].set(PW)
    app.run_extract()
    assert app.v["status"].get().startswith("OK")
    assert (files / "o.txt").read_bytes() == (files / "m.txt").read_bytes()
    app.v["ex_pass"].set(PW)
    app.run_extract()                                                              # output exists: refused
    assert "output file exists" in app.v["status"].get()


def test_errors_are_shown_not_raised(app, files):
    app.v["kg_pass"].set("short")
    app.v["kg_pass2"].set("short")
    app.run_keygen()
    assert "at least 12" in app.v["status"].get()
    app.v["kg_pass"].set(PW)
    app.v["kg_pass2"].set("different one")
    app.run_keygen()
    assert "differ" in app.v["status"].get()
    app.v["hy_carrier"].set(str(files / "missing.wav"))
    app.run_hide()
    assert app.v["status"].get().startswith("Error")


def test_benchmark_tab_runs_a_command_and_logs_output(app):
    app.run_benchmark(command=[sys.executable, "-c", "print('bench ok')"])
    t0 = time.time()
    while app._bench_running and time.time() - t0 < 20:
        app.update()
        time.sleep(0.05)
    app.update()
    assert not app._bench_running
    assert "bench ok" in app.log.get("1.0", "end") and "benchmark finished" in app.v["status"].get()

"""Week 6 (v9): the receiver can be set up entirely in the GUI without disturbing the sender's fields."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

from key_layer import signing as SIGN  # noqa: E402

tk = pytest.importorskip("tkinter")
import gui_real as G  # noqa: E402

PW = "tester-pass-12"


def _fingerprint(app):
    return app.log.get("1.0", "end").split("in person): ")[-1].split()[0]


@pytest.mark.skipif(not SIGN.available(), reason="needs liboqs with ML-DSA-65")
def test_full_flow_with_receiver_check(tmp_path):
    wavfile.write(str(tmp_path / "c.wav"), 44100,
                  np.random.default_rng(2).normal(0, 1500, 45 * 44100).astype(np.int16))
    (tmp_path / "m.txt").write_bytes(b"gui receiver check")
    from key_layer.stego_key import write_stego_key
    write_stego_key(tmp_path / "pair.key")
    try:
        app = G.App(interactive=False)
    except tk.TclError:
        pytest.skip("no display available for Tk")

    def put(**values):
        for key, value in values.items():
            app.v[key].set(str(value))

    def ok():
        assert app.v["status"].get().startswith("OK"), app.v["status"].get()

    try:
        put(kg_out=tmp_path / "k", kg_pass=PW, kg_pass2=PW, pin_store=tmp_path / "pins.json",
            hy_rpins=tmp_path / "rpins.json")
        app.run_keygen(); ok()
        put(sk_pass=PW, sk_pass2=PW)
        app.run_sign_keygen(); ok()
        sender_key = app.v["hy_sign"].get()
        put(pin_fp=_fingerprint(app))
        app.run_pin(); ok()
        put(rx_pass=PW, rx_pass2=PW)
        app.run_sign_ek(); ok()
        assert app.v["hy_sign"].get() == sender_key          # the receiver's key must not replace it
        put(rk_fp=_fingerprint(app))
        app.run_pin_receiver(); ok()
        put(hy_carrier=tmp_path / "c.wav", hy_file=tmp_path / "m.txt", hy_out=tmp_path / "s.wav", hy_signpass=PW, stego_key=tmp_path / "pair.key")
        app.run_hide(); ok()
        put(ex_pass=PW, ex_out=tmp_path / "o.txt")
        app.run_extract(); ok()
    finally:
        app.destroy()
    assert (tmp_path / "o.txt").read_bytes() == b"gui receiver check"

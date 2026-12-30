"""Week 6 (v9) D3 tool tests.

T31: a command with no --container flag writes container v2.
T32: every GUI tab that handles files or keys calls the real v2 facade.
"""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

CODE = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE))

import facade_cv2 as V  # noqa: E402
import tool_cli_v2 as CLI  # noqa: E402
from key_layer import signing as SIGN  # noqa: E402

pytestmark = pytest.mark.skipif(not SIGN.available(), reason="liboqs without ML-DSA-65")
PW, SECRET = "tester-pass-1", b"t31 t32 secret"


@pytest.fixture
def files(tmp_path):
    t = np.arange(44100 * 45)
    audio = 6000 * np.sin(t / 7.0) + np.random.default_rng(2).normal(0, 300, t.size)
    wavfile.write(str(tmp_path / "c.wav"), 44100, audio.astype(np.int16))
    (tmp_path / "m.txt").write_bytes(SECRET)
    from key_layer.stego_key import write_stego_key
    write_stego_key(tmp_path / "pair.key")
    return tmp_path


def test_t31_default_command_writes_v2(files, monkeypatch):
    d = files
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    monkeypatch.setenv(CLI.ENV_SIGN, PW)

    def run(*args):                                   # deliberately never adds --container
        return CLI.main([str(a) for a in args])

    assert run("keygen", "--out", d) == 0
    info = V.sign_keygen_info(d, PW, "alice")
    assert run("pin-add", "--store", d / "pins.json", "--name", "alice", "--vk", info["vk_path"],
               "--fingerprint", info["fingerprint"]) == 0
    ek, dk = next(d.glob("*.ek")), next(d.glob("*.dk.enc"))
    rid = V.sign_keygen_info(d, PW, "rid")
    V.pin_add(d / "rpins.json", "bob", rid["vk_path"], rid["fingerprint"])
    V.sign_ek(ek, rid["sk_path"], PW)
    assert run("hide", "--receiver-pins", d / "rpins.json", "--receiver", "bob", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", ek,
               "--sign", info["sk_path"], "--out", d / "s.wav", "--stego-key", d / "pair.key") == 0
    assert not (d / "s.wav.sig").exists()             # v1 writes a side-file signature, v2 does not
    out = V.extract(d / "s.wav", dk, PW, ek=ek, verify=True, pin_store=d / "pins.json",
                    sender="alice", out=d / "o.txt",
                    stego_key=V.load_stego_key(d / "pair.key"))  # the v2 reader accepts it
    assert out.out.read_bytes() == SECRET


def test_t32_gui_tabs_call_the_real_facade(files, monkeypatch):
    tk = pytest.importorskip("tkinter")
    import gui_real as G

    d = files
    assert G.F is V
    called = []

    def spy(name):
        real = getattr(V, name)

        def wrapper(*a, **k):
            called.append(name)
            return real(*a, **k)
        monkeypatch.setattr(G.F, name, wrapper)

    for name in ("keygen", "sign_keygen_info", "pin_add", "hide", "extract"):
        spy(name)
    try:
        app = G.App(interactive=False)
    except tk.TclError:
        pytest.skip("no display available for Tk")
    try:
        def put(**values):
            for key, value in values.items():
                app.v[key].set(str(value))

        put(kg_out=d / "k", kg_pass=PW, kg_pass2=PW)
        app.run_keygen()
        put(sk_pass=PW, sk_pass2=PW)
        app.run_sign_keygen()
        put(pin_store=d / "pins.json", pin_fp=app.log.get("1.0", "end").split("in person): ")[1].split()[0])
        app.run_pin()
        put(hy_carrier=d / "c.wav", hy_file=d / "m.txt", hy_out=d / "s.wav", hy_signpass=PW, stego_key=d / "pair.key")
        from key_layer.sender_auth import PinStore, generate_sender_keys   # not the spied facade calls
        rid = generate_sender_keys(d, PW, basename="rid")
        PinStore(d / "rpins.json").add("bob", rid["vk_path"], rid["fingerprint"])
        V.sign_ek(app.v["hy_ek"].get(), rid["sk_path"], PW)
        put(hy_rpins=d / "rpins.json", hy_receiver="bob")
        app.run_hide()
        put(ex_pass=PW, ex_out=d / "o.txt")
        app.run_extract()
        assert app.v["status"].get().startswith("OK"), app.v["status"].get()
    finally:
        app.destroy()
    assert called == ["keygen", "sign_keygen_info", "pin_add", "hide", "extract"]
    assert (d / "o.txt").read_bytes() == SECRET

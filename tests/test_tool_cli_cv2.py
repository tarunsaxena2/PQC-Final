"""Facade + CLI on Uday's container v2 (--container v2): flags, signature inside the container, no magic, error codes."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

CODE = Path(__file__).resolve().parents[1] / "code"
sys.path.insert(0, str(CODE))

import facade_cv2 as V  # type: ignore # noqa: E402
import tool_cli_v2 as CLI  # type: ignore # noqa: E402
from key_layer import signing as SIGN  # type: ignore # noqa: E402

PW, SPW, SECRET = "tester-pass-1", "signer-pass-1", b"week5 secret on container v2"
pytestmark = pytest.mark.skipif(not SIGN.available(), reason="liboqs without ML-DSA-65")


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    monkeypatch.setenv(CLI.ENV_SIGN, SPW)
    t = np.arange(44100 * 45)          # v3 allows 10% of the capacity, so the carrier is long
    wavfile.write(str(tmp_path / "c.wav"), 44100,
                  (6000 * np.sin(t / 7.0) + np.random.default_rng(2).normal(0, 300, t.size)).astype(np.int16))
    (tmp_path / "m.txt").write_bytes(SECRET)

    from key_layer.stego_key import write_stego_key # type: ignore
    write_stego_key(tmp_path / "pair.key")        # F-11: v2 hide and extract need the pair's stego key

    def run(*args):
        a = [str(x) for x in args]
        if a[0] in ("hide", "extract") and "--stego-key" not in a:
            a += ["--stego-key", str(tmp_path / "pair.key")]
        # v9: v2 hide must be signed and extract needs the pinned sender; add them unless the test sets its own
        if a[0] == "hide" and "--sign" not in a:
            a += ["--sign", str(tmp_path / "alice.sigsk.enc")]
        if a[0] == "extract" and "--pin-store" not in a:
            a += ["--pin-store", str(tmp_path / "pins.json"), "--sender", "alice"]
        if a[0] == "hide":                       # F-04: sign the receiver key used and pin its signer
            ek = a[a.index("--ek") + 1]
            V.sign_ek(ek, tmp_path / "rid.sigsk.enc", SPW, overwrite=True)
            a += ["--receiver-pins", str(tmp_path / "rpins.json"), "--receiver", "bob"]
        return CLI.main(["--container", "v2"] + a)
    rid = V.sign_keygen_info(tmp_path, SPW, "rid")
    V.pin_add(tmp_path / "rpins.json", "bob", rid["vk_path"], rid["fingerprint"])
    assert run("keygen", "--out", tmp_path, "--plain") == 0
    info = V.sign_keygen_info(tmp_path, SPW, "alice")
    assert run("pin-add", "--store", tmp_path / "pins.json", "--name", "alice", "--vk", info["vk_path"],
               "--fingerprint", info["fingerprint"]) == 0
    return run, tmp_path


def hide(run, d, *extra, out="s.wav", ek="receiver_768.ek"):
    return run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", d / ek, "--out", d / out, *extra)


def extract(run, d, *extra, stego="s.wav", out="o.txt", ek=True):
    more = ["--ek", d / "receiver_768.ek"] if ek else []
    return run("extract", "--stego", d / stego, "--dk", d / "receiver_768.dk.enc", "--out", d / out, *more, *extra)


def test_plain_roundtrip(env):
    run, d = env
    assert hide(run, d) == 0 and extract(run, d) == 0
    assert (d / "o.txt").read_bytes() == SECRET


def test_no_v1_magic_in_embedded_bytes(env):
    run, d = env
    hide(run, d)
    _, clip = wavfile.read(str(d / "s.wav"))
    from audio_layer import audio_core as A # type: ignore
    assert b"PQCS" not in A.extract_header(clip, 2000)


def test_sign_inside_container_no_sig_file(env, capsys):
    run, d = env
    assert hide(run, d, "--sign", d / "alice.sigsk.enc") == 0
    assert not (d / "s.wav.sig").exists()
    assert extract(run, d, "--verify", "--pin-store", d / "pins.json", "--sender", "alice") == 0
    assert "VALID" in capsys.readouterr().out and (d / "o.txt").read_bytes() == SECRET


def test_unsigned_file_with_verify_exit3(env):
    run, d = env
    V.hide(d / "c.wav", d / "m.txt", d / "receiver_768.ek", 768, "pqc", out=d / "s.wav",   # CLI refuses unsigned
           stego_key=V.load_stego_key(d / "pair.key"))
    assert extract(run, d, "--verify", "--pin-store", d / "pins.json", "--sender", "alice") == 3 and not (d / "o.txt").exists()


def test_wrong_sender_key_exit3(env):
    run, d = env
    bob = V.sign_keygen_info(d, SPW, "bob")
    assert run("pin-add", "--store", d / "pins.json", "--name", "bob", "--vk", bob["vk_path"],
               "--fingerprint", bob["fingerprint"]) == 0
    hide(run, d, "--sign", d / "alice.sigsk.enc")
    assert extract(run, d, "--verify", "--pin-store", d / "pins.json", "--sender", "bob") == 3
    assert extract(run, d, "--verify", "--pin-store", d / "pins.json", "--sender", "nobody") == 3
    assert not (d / "o.txt").exists()


def test_pin_add_wrong_fingerprint_and_v1_refusal(env):
    run, d = env
    carol = V.sign_keygen_info(d, SPW, "carol")
    assert run("pin-add", "--store", d / "pins.json", "--name", "carol", "--vk", carol["vk_path"],
               "--fingerprint", "0000-0000-0000-0000-0000-0000-0000-0000") == 4
    assert "carol" not in V.PinStore(d / "pins.json").names()
    assert CLI.main(["--container", "v1", "pin-add", "--store", str(d / "pins.json"), "--name", "x", "--vk", str(carol["vk_path"]),
                     "--fingerprint", "x"]) == 2


def test_verify_needs_sender_name_exit2(env):
    run, d = env
    hide(run, d, "--sign", d / "alice.sigsk.enc")
    assert extract(run, d, "--verify", "--pin-store", d / "pins.json") == 2


def test_ct_file_roundtrip_and_missing(env, capsys):
    run, d = env
    assert hide(run, d, "--ct-file", d / "ct.bin", "--sign", d / "alice.sigsk.enc") == 0
    assert extract(run, d, "--ct-file", d / "ct.bin", "--verify", "--pin-store", d / "pins.json", "--sender", "alice") == 0
    (d / "o.txt").unlink()
    assert extract(run, d) == 4 and "--ct-file" in capsys.readouterr().err
    assert extract(run, d, "--ct-file", d / "nope.bin") == 5


def test_missing_ek_on_extract_exit5(env):
    run, d = env
    hide(run, d)
    assert extract(run, d, ek=False) == 5


def test_wrong_passphrase_and_wrong_receiver_key(env, monkeypatch, tmp_path_factory):
    run, d = env
    hide(run, d)
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, "a-wrong-pass-9")
    assert extract(run, d) == 4
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    other = tmp_path_factory.mktemp("rk")
    assert run("keygen", "--out", other, "--plain") == 0
    assert run("extract", "--stego", d / "s.wav", "--dk", other / "receiver_768.dk.enc", "--ek", other / "receiver_768.ek",
               "--out", d / "x.txt") in (4, 6)
    assert not (d / "x.txt").exists()


def test_qkdsim_needs_key_file(env):
    run, d = env
    assert run("qkd-keyfile", "--out", d / "q.key") == 0
    assert hide(run, d, "--mode", "hybrid-qkdsim", "--qkd-key-file", d / "q.key") == 0
    assert extract(run, d) == 4                       # the mode is hidden: no key file = authentication failure
    assert extract(run, d, "--qkd-key-file", d / "q.key") == 0 and (d / "o.txt").read_bytes() == SECRET


def test_hybrid_x25519_roundtrip_with_sign(env):
    run, d = env
    assert run("keygen", "--out", d / "hy", "--hybrid") == 0
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", d / "hy" / "receiver_768_hybrid.ek",
               "--mode", "hybrid-x25519", "--out", d / "h.wav", "--sign", d / "alice.sigsk.enc") == 0
    assert run("extract", "--stego", d / "h.wav", "--dk", d / "hy" / "receiver_768_hybrid.dk.enc", "--ek",
               d / "hy" / "receiver_768_hybrid.ek", "--verify", "--pin-store", d / "pins.json", "--sender", "alice", "--out", d / "oh.txt") == 0
    assert (d / "oh.txt").read_bytes() == SECRET


def test_gcm_free_payload_too_large_exit7_and_unsupported_audio_exit6(env):
    run, d = env
    (d / "big.bin").write_bytes(os.urandom(300000))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "big.bin", "--ek", d / "receiver_768.ek",
               "--out", d / "z.wav") == 7
    wavfile.write(str(d / "st.wav"), 44100, np.zeros((44100, 2), dtype=np.int16))
    assert run("hide", "--carrier", d / "st.wav", "--file", d / "m.txt", "--ek", d / "receiver_768.ek",
               "--out", d / "z.wav") == 6
    assert extract(run, d, stego="c.wav") in (4, 6)


def test_failed_sign_leaves_no_files(env, monkeypatch):
    run, d = env
    monkeypatch.setenv(CLI.ENV_SIGN, "not-the-pass-1")
    assert hide(run, d, "--ct-file", d / "ct.bin", "--sign", d / "alice.sigsk.enc") == 4
    assert not (d / "s.wav").exists() and not (d / "ct.bin").exists()


def test_max_payload_estimate_is_honest(env):
    run, d = env
    n = V.max_payload_bytes(d / "c.wav", 768, "pqc", signed=True, stego_key=bytes(32))
    (d / "edge.bin").write_bytes(os.urandom(n))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "edge.bin", "--ek", d / "receiver_768.ek",
               "--out", d / "e.wav") == 0
    (d / "over.bin").write_bytes(os.urandom(n + 1))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "over.bin", "--ek", d / "receiver_768.ek",
               "--out", d / "e2.wav") == 7


def test_keygen_default_is_hybrid_at_768_and_mode_follows_key(env):
    run, d = env
    assert run("keygen", "--out", d / "dflt") == 0
    assert (d / "dflt" / "receiver_768_hybrid.ek").exists()          # default at 768: X25519 + ML-KEM-768
    assert not (d / "dflt" / "receiver_768.ek").exists()
    ek, dk = d / "dflt" / "receiver_768_hybrid.ek", d / "dflt" / "receiver_768_hybrid.dk.enc"
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", ek, "--out", d / "dh.wav",
               "--sign", d / "alice.sigsk.enc") == 0                   # no --mode: follows the key file
    assert run("extract", "--stego", d / "dh.wav", "--dk", dk, "--ek", ek, "--verify", "--pin-store", d / "pins.json",
               "--sender", "alice", "--out", d / "odh.txt") == 0
    assert (d / "odh.txt").read_bytes() == SECRET


def test_keygen_plain_and_other_levels(env):
    run, d = env
    assert run("keygen", "--out", d / "p", "--plain") == 0
    assert (d / "p" / "receiver_768.ek").exists()
    assert run("keygen", "--out", d / "l5", "--level", "512") == 0   # hybrid exists for 768 only
    assert (d / "l5" / "receiver_512.ek").exists()


def test_v1_keygen_default_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv(CLI.ENV_PASSPHRASE, PW)
    assert CLI.main(["--container", "v1", "keygen", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "receiver_768.ek").exists()                    # container v1 path keeps plain keys


def test_explicit_backend_is_passed_through_the_glue(env):
    run, d = env
    assert hide(run, d, "--backend", "liboqs") == 0
    assert extract(run, d, "--backend", "liboqs") == 0
    assert (d / "o.txt").read_bytes() == SECRET


def test_t20_t21_cli_rejects_oversize_float_stereo_and_policy(env):
    run, d = env
    from scipy.io import wavfile as wf
    t = np.arange(44100 * 12)
    wf.write(str(d / "f.wav"), 44100, (0.1 * np.sin(t / 7.0)).astype(np.float32))
    wf.write(str(d / "st.wav"), 44100, np.stack([(3000 * np.sin(t / 7.0)).astype(np.int16)] * 2, axis=1))
    for bad in ("f.wav", "st.wav"):
        assert run("hide", "--carrier", d / bad, "--file", d / "m.txt", "--ek", d / "receiver_768.ek", "--out", d / "x.wav") == 6
        assert not (d / "x.wav").exists()
    (d / "big.bin").write_bytes(os.urandom(V.max_payload_bytes(d / "c.wav", 768, "pqc", signed=True, stego_key=bytes(32)) + 50))
    assert run("hide", "--carrier", d / "c.wav", "--file", d / "big.bin", "--ek", d / "receiver_768.ek", "--out", d / "x.wav") == 7
    assert not (d / "x.wav").exists()


def test_header_is_not_a_fixed_pattern_in_the_stego(env):
    run, d = env
    assert hide(run, d) == 0
    from scipy.io import wavfile as wf
    from audio_layer import audio_core as A # type: ignore
    _, s = wf.read(str(d / "s.wav"))
    n = 100
    assert A.extract_header(s, n)[:4] != b"PQCS"
    # F-11: the positions come from the secret stego key, so another key finds nothing
    from key_layer.stego_key import write_stego_key # type: ignore
    write_stego_key(d / "other.key")
    assert extract(run, d, "--stego-key", d / "other.key") == 6 and not (d / "o.txt").exists()


# ---- audio-layer errors from the ported layer (V8-4, V8-6): clean messages and exit codes -----------------------------
def _named(name, msg="x"):
    return type(name, (Exception,), {})(msg)


@pytest.mark.parametrize("name,cls,code", [
    ("AudioFormatError", V.BadCarrierError, 6), ("PolicyError", V.PayloadTooLargeError, 7),
    ("CapacityError", V.PayloadTooLargeError, 7), ("SyncError", V.BadStegoFileError, 6),
    ("EccError", V.BadStegoFileError, 6), ("HeaderError", V.KeyMismatchError, 4)])
def test_audio_layer_errors_are_mapped(name, cls, code):
    e = V.map_audio_error(_named(name, "detail here"))
    assert isinstance(e, cls) and "detail here" in str(e) and V.exit_code_for(e) == code
    assert V.map_audio_error(ValueError("other")) is None


def test_cover_reuse_error_is_a_clean_facade_error():
    e = V.map_audio_error(_named("CoverReuseError"))
    assert isinstance(e, V.FacadeError) and "different cover" in str(e)


def test_extract_maps_sync_and_ecc_errors_to_exit_6(env, monkeypatch, capsys):
    run, d = env
    assert hide(run, d) == 0

    def boom(*a, **k):
        raise _named("SyncError", "best distance 31")
    monkeypatch.setattr(V.AudioAdapter, "read_blob", staticmethod(boom))
    assert extract(run, d) == 6
    err = capsys.readouterr().err
    assert "Error:" in err and "hidden data was not found" in err and "Traceback" not in err
    assert not (d / "o.txt").exists()


def test_hide_maps_audio_format_error_and_leaves_no_file(env, monkeypatch, capsys):
    run, d = env

    def boom(*a, **k):
        raise _named("AudioFormatError", "44.1 kHz only")
    monkeypatch.setattr(V.AudioAdapter, "embed", staticmethod(boom))
    assert hide(run, d) == 6
    assert "mono 16-bit PCM" in capsys.readouterr().err and not (d / "s.wav").exists()


def test_facade_passes_position_seed(env, monkeypatch):
    run, d = env
    made, used = [], []
    real_seed, real_embed = V.position_seed, V.V3.embed_all_v3

    def seed_spy(*a):
        made.append(real_seed(*a))
        return made[-1]

    def embed_spy(*a, **k):
        used.append(a[4])
        return real_embed(*a, **k)

    monkeypatch.setattr(V, "position_seed", seed_spy)
    monkeypatch.setattr(V.V3, "embed_all_v3", embed_spy)
    assert hide(run, d) == 0
    assert used[0] in made and len(used[0]) == 16

"""Dashboard metrics against hand-worked values, and a real hide / extract round trip."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
import extras as X  # noqa: E402
import metrics as M  # noqa: E402
import pdf_report as PDF  # noqa: E402
import pipeline as P  # noqa: E402
import robustness as R  # noqa: E402


def test_metric_values():
    x = np.array([100, -100, 100, -100], dtype=np.int16)
    y = np.array([101, -100, 100, -102], dtype=np.int16)
    assert M.mse(x, y) == pytest.approx(1.25)
    assert M.rmse(x, y) == pytest.approx(np.sqrt(1.25))
    assert M.psnr_db(x, y) == pytest.approx(10 * np.log10(32767 ** 2 / 1.25))
    assert M.snr_db(x, y) == pytest.approx(10 * np.log10(40000 / 5))
    assert M.correlation(x, y) == pytest.approx(np.corrcoef(x, y)[0, 1])
    assert M.ber(b"\x00", b"\x81") == pytest.approx(0.25)
    assert M.ssim(x, x) == pytest.approx(1.0)
    assert M.ssim(x, -x) < 1.0


def _extract(run, passphrase):
    return P.decrypt(run["stego"], run["dk"], passphrase, run["qkd_file"], run["backend"])


def _clip(path, seconds=2):
    rng = np.random.default_rng(3)
    wavfile.write(str(path), 44100, rng.normal(0, 3000, 44100 * seconds).astype(np.int16))
    return path


@pytest.mark.parametrize("mode,gcm", [("pqc", False), ("pqc", True), ("hybrid-x25519", False),
                                      ("hybrid-qkdsim", False)])
def test_round_trip(tmp_path, mode, gcm):
    msg = "secret पाठ 123"
    run = P.run_hide(_clip(tmp_path / "c.wav"), msg, tmp_path / "w", "passphrase-1", 768, mode, gcm)
    ext = _extract(run, "passphrase-1")
    assert ext["data"].decode("utf-8") == msg
    assert ext["stego_sha_before"] == ext["stego_sha_after"]
    rec = json.loads(P.hide_record(run))
    assert P.embedded_bit_errors(run["stego"], run["_keys_for_analysis"], bytes.fromhex(rec["header_hex"]),
                                 bytes.fromhex(rec["body_hex"]))[0] == 0
    assert ext["_keys_for_analysis"] == run["_keys_for_analysis"]
    assert msg not in P.hide_record(run) and run["_keys_for_analysis"].hex() not in P.hide_record(run)
    assert all(v >= 0 for v in list(run["times_hide"].values()) + list(ext["times_extract"].values()))
    av = P.avalanche(run, trials=8)
    assert 30 < av[1]["mean_percent"] < 70 and 40 < av[3]["mean_percent"] < 60


def test_wrong_passphrase_and_damage(tmp_path):
    run = P.run_hide(_clip(tmp_path / "c.wav"), "abc", tmp_path / "w", "passphrase-1")
    with pytest.raises(P.F.FacadeError):
        _extract(run, "passphrase-2")
    rate, s = wavfile.read(run["stego"])
    s = s.copy()
    s[len(s) // 2:len(s) // 2 + 20000] = 0
    wavfile.write(str(run["stego"]), rate, s)
    with pytest.raises(P.F.FacadeError):
        _extract(run, "passphrase-1")


def test_qber_is_measured():
    clean = P.measure_qber(0.02, sessions=10, seed=1)
    eve = P.measure_qber(0.02, eve=True, sessions=10, seed=1)
    assert 0.0 < clean["qber_mean"] < 0.06 and eve["qber_mean"] > 0.18


def test_decrypt_own_file_and_key_trace(tmp_path):
    run = P.run_hide(_clip(tmp_path / "c.wav"), "own file", tmp_path / "w", "passphrase-1")
    res = P.decrypt(run["stego"], run["dk"], "passphrase-1")
    assert res["data"] == b"own file"
    assert res["trace"]["ss_fp"] == run["trace"]["ss_fp"]
    assert res["trace"]["keys"] == run["trace"]["keys"]
    assert res["trace"]["header"]["ct_fp"] == run["trace"]["ct_fp"]
    other = P.run_hide(tmp_path / "c.wav", "x", tmp_path / "w2", "passphrase-1")
    with pytest.raises(P.F.FacadeError) as err:            # another receiver's key: different secret, MAC fails
        P.decrypt(run["stego"], other["dk"], "passphrase-1")
    assert err.value.trace["ss_fp"] != run["trace"]["ss_fp"]
    with pytest.raises(P.F.FacadeError) as err:            # wrong passphrase: no secret at all
        P.decrypt(run["stego"], run["dk"], "passphrase-2")
    assert "ss_fp" not in err.value.trace


def test_robustness_rows_are_measured(tmp_path):
    run = P.run_hide(_clip(tmp_path / "c.wav"), "attack me", tmp_path / "w", "passphrase-1")
    names = ["No attack (control)", "White noise, 16 LSB", "Volume 50 %", "Trim 1024 samples from start"]
    rows = R.run(names, run["stego"].read_bytes(), run["dk"].read_bytes(), "passphrase-1", b"attack me",
                 run["_keys_for_analysis"], json.loads(P.hide_record(run)))
    by = {r["Attack"]: r for r in rows}
    assert by[names[0]]["Message recovered"] == "yes" and by[names[0]]["BER total"] == 0
    for name in names[2:]:
        assert by[name]["Message recovered"] == "NO" and by[name]["BER total"] > 0
    assert by[names[1]]["SNR vs stego (dB)"] == pytest.approx(10 * np.log10(3000 ** 2 / 16 ** 2), abs=1.0)
    no_record = R.run(names[:1], run["stego"].read_bytes(), run["dk"].read_bytes(), "passphrase-1", b"attack me",
                      run["_keys_for_analysis"])
    assert no_record[0]["Message recovered"] == "yes" and no_record[0]["BER total"] is None


@pytest.mark.skipif(not X.S.available(), reason="liboqs ML-DSA-65 is not available")
def test_signatures():
    vk, sk = X.S.generate_signing_keys()
    signature, _ = X.sign_stego(sk, b"stego bytes")
    assert X.verify_stego(vk, b"stego bytes", signature)[:2] == (True, False)
    assert X.verify_stego(X.S.generate_signing_keys()[0], b"stego bytes", signature)[0] is False
    check = X.receiver_key_check(bytes(1184), 768)
    assert check["genuine"] and not check["swapped"]


def test_file_hide_and_steganalysis(tmp_path):
    clip = _clip(tmp_path / "c.wav")
    blob = bytes(range(256)) * 4
    run = P.run_hide(clip, blob, tmp_path / "w", "passphrase-1")
    assert _extract(run, "passphrase-1")["data"] == blob
    _, x = P.read_wav(clip)
    _, y = P.read_wav(run["stego"])
    same, _ = X.steganalysis(x, x, 1099)
    marked, _ = X.steganalysis(x, y, 1099)
    assert all(r["Chi-square"] == 0 for r in same) and marked[2]["Chi-square"] > 0


def test_pdf_report_with_and_without_original():
    x = (3000 * np.sin(np.arange(44100) / 9)).astype(np.int16)
    y = x.copy()
    y[::7] += 1
    d = {"header": {"level": 768, "mode": "pqc", "cipher": "AES-CBC", "header_bytes": 1099}, "backend": "test",
         "message_bytes": 5, "stego_sha": "0" * 64, "unchanged": True, "quality": M.all_quality(x, y),
         "bits": (0, 9000), "ber_message": 0.0, "qber": {"qber_mean": 0.02}, "qber_eve": {"qber_mean": 0.27},
         "avalanche": [{"test": "t", "mean_percent": 50.0, "sd": 1.0, "trials": 64}],
         "imperceptibility": M.imperceptibility(x, y), "time_hide": {"a": 1.0}, "time_extract": {"b": 2.0},
         "steg": None, "signature": (True, False, 1.0), "robustness": None}
    full = PDF.build(d)
    assert full.startswith(b"%PDF") and len(full) > 5000
    d.update(quality=None, bits=None, ber_message=None, imperceptibility=None, signature=None,
             time_hide={})
    assert PDF.build(d).startswith(b"%PDF")


def test_app_remembers_what_it_hid(tmp_path):
    run = P.run_hide(_clip(tmp_path / "c.wav"), "remember me", tmp_path / "w", "passphrase-1")
    run["cover_bytes"] = run["carrier"].read_bytes()
    P.remember(run)
    assert P.HIDES[run["stego_sha"]]["message"] == b"remember me"
    assert P.HIDES[run["stego_sha"]]["cover"] == run["cover_bytes"]

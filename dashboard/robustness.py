"""Attacks a stego file and measures what survives.

Noise, trimming, resampling, MP3 and alignment are the PROJECT's own E7 functions (scripts/e7_robustness.py).
Only the two volume changes are added here. Every row is measured: the real extract() is run on the attacked
file and the embedded bits are read back and counted.
"""
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

import metrics as M
import pipeline as P

sys.path.insert(0, str(P.ROOT / "scripts"))
import e7_robustness as E7  # noqa: E402


def _volume(s, gain):
    return np.clip(np.rint(s * gain), -32768, 32767).astype(np.int16)


# name: (function(samples, path) -> samples, needs ffmpeg)
ATTACKS = {"No attack (control)": (lambda s, p: s.copy(), False)}
for _sig in (0.5, 1, 2, 4, 8, 16):
    ATTACKS["White noise, %g LSB" % _sig] = (lambda s, p, sig=_sig: E7.noisy(s, sig, 0), False)
ATTACKS.update({
    "Volume 99 %": (lambda s, p: _volume(s, 0.99), False),
    "Volume 50 %": (lambda s, p: _volume(s, 0.50), False),
    "Trim 1 sample from start": (lambda s, p: s[1:], False),
    "Trim 1024 samples from start": (lambda s, p: s[1024:], False),
    "Trim 100 samples from end": (lambda s, p: s[:-100], False),
    "Trim last 1 s, pad back to length": (lambda s, p: E7.pad_to(s[:-44100], len(s)), False),
    "Resample to 22050 Hz and back": (lambda s, p: E7.via_resample(p, 22050), True),
    "Resample to 48000 Hz and back": (lambda s, p: E7.via_resample(p, 48000), True),
    "MP3 320 kbps": (lambda s, p: E7.via_mp3(p, 320), True),
    "MP3 192 kbps": (lambda s, p: E7.via_mp3(p, 192), True),
    "MP3 128 kbps": (lambda s, p: E7.via_mp3(p, 128), True),
})


def has_ffmpeg():
    return shutil.which("ffmpeg") is not None


def run(names, stego: bytes, dk: bytes, passphrase, expected: bytes, keys: bytes, record=None, qkd=None,
        backend="auto"):
    """One row per attack. BER needs `record` (what the sender embedded); recovery does not."""
    rows = []
    with tempfile.TemporaryDirectory(prefix="pqc_attack_") as tmp, P._LOCK:
        tmp = Path(tmp)
        src = tmp / "stego.wav"
        src.write_bytes(stego)
        (tmp / "receiver.dk.enc").write_bytes(dk)
        qkd_file = None
        if qkd:
            qkd_file = tmp / "qkd.key"
            qkd_file.write_bytes(qkd)
        rate, s = wavfile.read(src)
        old_tmp, E7.TMP = E7.TMP, tmp          # E7's ffmpeg steps write their files here, not into the repo
        try:
            for name in names:
                fn, ffmpeg = ATTACKS[name]
                if ffmpeg and (not has_ffmpeg() or rate != 44100):
                    rows.append(_row(name, note="not run: needs %s" %
                                     ("ffmpeg on PATH" if not has_ffmpeg() else "a 44100 Hz file")))
                    continue
                try:
                    out = fn(s, src)
                except Exception as exc:
                    rows.append(_row(name, note="attack could not run: %s" % type(exc).__name__))
                    continue
                rows.append(_measure(name, s, out, rate, tmp, passphrase, expected, keys, record, qkd_file, backend))
                if ffmpeg:                     # these also shift the audio, so measure again after re-aligning
                    aligned, lag = E7.align(s, out)
                    if lag:
                        rows.append(_measure("%s, re-aligned (lag %d)" % (name, lag), s, aligned, rate, tmp, passphrase,
                                             expected, keys, record, qkd_file, backend))
        finally:
            E7.TMP = old_tmp
    return rows


def _row(name, recovered=None, ber=None, header=None, body=None, snr=None, samples=None, note=""):
    return {"Attack": name, "Message recovered": "-" if recovered is None else ("yes" if recovered else "NO"),
            "BER total": ber, "BER header": header, "BER body": body,
            "SNR vs stego (dB)": snr, "Samples": samples, "Note": note}


def _measure(name, s, out, rate, tmp, passphrase, expected, keys, record, qkd_file, backend):
    path = tmp / "attacked.wav"
    wavfile.write(path, rate, out)
    note, ber, header, body = "", None, None, None
    try:
        got = P.decrypt(path, tmp / "receiver.dk.enc", passphrase, qkd_file, backend)["data"]
        recovered = got == expected
    except Exception as exc:
        recovered, note = False, str(exc)
    if record:
        h, b = bytes.fromhex(record["header_hex"]), bytes.fromhex(record["body_hex"])
        try:
            got_h = P.A.extract_header(out, len(h))
            got_b = P.A.extract_body(out, keys[16:32], header_len=len(h), body_len=len(b))
            ber, header, body = E7.ber(h + b, got_h + got_b), E7.ber(h, got_h), E7.ber(b, got_b)
        except Exception as exc:
            note = note or "bits could not be read: %s" % exc
    same = out.shape == s.shape
    snr = M.snr_db(s, out) if same and not np.array_equal(s, out) else None
    return _row(name, recovered, ber, header, body, snr, int(out.size), note)

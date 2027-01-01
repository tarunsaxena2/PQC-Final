r"""Scripted demo for the viva and the backup video: keygen, hide, extract, then the failure cases.

    python code\demo.py                              # uses audio\carriers\speech1.wav if present, else a synthetic clip
    python code\demo.py --carrier audio\carriers\music1.wav --pause     # waits for Enter between steps (for recording)
    python code\demo.py --mode hybrid-qkdsim --gcm --backend liboqs
Files go to demo_out\ (ignored by git). The passphrase is a fixed demo value unless PQC_STEGO_PASSPHRASE is set.
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from scipy.io import wavfile  # noqa: E402

import facade_real as F  # noqa: E402
from audio_layer.audio_io import load_wav  # noqa: E402

DEMO_PASSPHRASE = "demo-passphrase-2026"


def psnr(x, y):
    mse = np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767.0 ** 2 / mse)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carrier", default=None)
    ap.add_argument("--mode", default="pqc", choices=("pqc", "hybrid-x25519", "hybrid-qkdsim"))
    ap.add_argument("--backend", default="auto", choices=("auto", "liboqs", "openssl", "pure-python"))
    ap.add_argument("--gcm", action="store_true")
    ap.add_argument("--pause", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "demo_out"))
    a = ap.parse_args()
    pw = os.environ.get("PQC_STEGO_PASSPHRASE") or DEMO_PASSPHRASE
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def step(title):
        print("\n=== %s ===" % title)
        if a.pause:
            input("(press Enter) ")

    carrier = Path(a.carrier) if a.carrier else ROOT / "audio" / "carriers" / "speech1.wav"
    if not carrier.is_file():
        carrier = out / "synthetic_carrier.wav"
        t = np.arange(20 * 44100) / 44100.0
        wavfile.write(str(carrier), 44100, (6000 * np.sin(2 * np.pi * 220 * t) + 2500 * np.sin(2 * np.pi * 523 * t)
                                           + np.random.default_rng(1).normal(0, 300, t.size)).astype(np.int16))
        print("No carrier given: using a synthetic 20 s clip.")
    secret = out / "secret.txt"
    secret.write_text("Top secret demo message: hybrid ML-KEM audio steganography.\n" * 20, encoding="utf-8")
    ok = True

    step("Which ML-KEM back-end is active")
    print(F.backend_banner(a.backend))
    print("Carrier: %s   capacity %d bytes" % (carrier.name, F.capacity(carrier)))

    step("1. Receiver creates the key pair (the secret key is stored encrypted with the passphrase)")
    ek, dk = F.keygen(768, out / "keys", pw, backend=a.backend, hybrid=(a.mode == "hybrid-x25519"))
    print("public key: %s\nsecret key: %s (encrypted)" % (ek.name, dk.name))
    qkd = None
    if a.mode == "hybrid-qkdsim":
        from key_layer import write_qkd_keyfile
        qkd = write_qkd_keyfile(out / "sim_qkd.key")
        print("simulated-QKD key file: %s (a SIMULATION, shared out of band)" % qkd.name)

    step("2. Sender hides the file inside the audio (mode %s, %s)" % (a.mode, "AES-GCM" if a.gcm else "AES-CBC + HMAC"))
    stego = F.hide(carrier, secret, ek, 768, a.mode, qkd_key_file=qkd, out=out / "stego.wav", backend=a.backend, gcm=a.gcm)
    x, _ = load_wav(carrier)
    y, _ = load_wav(stego)
    print("hidden %d bytes; stego file %s; PSNR original vs stego: %.1f dB (higher = less audible change)" % (
        secret.stat().st_size, stego.name, psnr(x, y)))

    step("3. Receiver extracts the file with the right key and passphrase")
    got = F.extract(stego, dk, pw, qkd_key_file=qkd, out=out / "recovered.txt", backend=a.backend)
    same = got.read_bytes() == secret.read_bytes()
    ok &= same
    print("recovered file identical to the original: %s" % same)

    step("4. Failure cases: nothing is written and the error does not leak anything")
    for title, fn in (
        ("wrong passphrase", lambda: F.extract(stego, dk, "not-the-passphrase!", qkd_key_file=qkd, out=out / "x1.txt", backend=a.backend)),
        ("another receiver's key", lambda: F.extract(stego, F.keygen(768, out / "other", pw, backend=a.backend, hybrid=(a.mode == "hybrid-x25519"))[1], pw, qkd_key_file=qkd, out=out / "x2.txt", backend=a.backend)),
    ):
        try:
            fn()
            print("%-24s NOT REFUSED (unexpected)" % title)
            ok = False
        except F.FacadeError as exc:
            print("%-24s refused: %s" % (title, exc))
    if a.mode == "hybrid-qkdsim":
        try:
            F.extract(stego, dk, pw, out=out / "x3.txt", backend=a.backend)
            ok = False
        except F.MissingQkdKeyFileError as exc:
            print("%-24s refused: %s" % ("missing QKD key file", exc))
    z, rate = load_wav(stego)
    z = z.copy()
    z[len(z) // 3: len(z) // 3 + 120000] += 40
    wavfile.write(str(out / "tampered.wav"), rate, z)
    try:
        F.extract(out / "tampered.wav", dk, pw, qkd_key_file=qkd, out=out / "x4.txt", backend=a.backend)
        print("%-24s NOT REFUSED (unexpected)" % "tampered audio")
        ok = False
    except F.FacadeError as exc:
        print("%-24s refused: %s" % ("tampered audio", exc))
    print("\nNo output files after failures: %s" % (not any((out / n).exists() for n in ("x1.txt", "x2.txt", "x3.txt", "x4.txt"))))
    print("\nDEMO %s" % ("PASSED" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

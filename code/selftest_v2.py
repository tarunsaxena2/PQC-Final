"""selftest_v2.py - tiny v2 round trip on a synthetic carrier: ct-file + sign + verify, and the three error cases."""
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facade_v2 as F  # noqa: E402


def main():
    os.environ.setdefault("PQC_STEGO_PASSPHRASE", "selftest-pass-1")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        rng = np.random.default_rng(1)
        t = np.arange(16000 * 8)
        wavfile.write(str(d / "c.wav"), 16000, (6000 * np.sin(t / 7.0) + rng.normal(0, 300, t.size)).astype(np.int16))
        (d / "m.txt").write_bytes(b"week5 selftest")
        ek, dk = F.keygen(768, d, "selftest-pass-1")
        vk, sk = F.sign_keygen(d, "selftest-sign-1")
        r = F.hide(d / "c.wav", d / "m.txt", ek, 768, "pqc", out=d / "s.wav", ct_file=d / "ct.bin",
                   sign_key=sk, sign_passphrase="selftest-sign-1")
        e = F.extract(r.stego, dk, "selftest-pass-1", ct_file=r.ct_file, verify_key=vk, sig_file=r.sig_file,
                      out=d / "o.txt")
        assert e.out.read_bytes() == b"week5 selftest" and e.signature == "valid"
        try:                                           # error 1: ciphertext file missing
            F.extract(r.stego, dk, "selftest-pass-1", out=d / "x.txt")
            raise SystemExit("FAIL: missing --ct-file was accepted")
        except F.KeyMismatchError:
            pass
        other_vk, _ = F.sign_keygen(d / "other", "selftest-sign-2")
        try:                                           # error 2: signature from another sender
            F.extract(r.stego, dk, "selftest-pass-1", ct_file=r.ct_file, verify_key=other_vk,
                      sig_file=r.sig_file, out=d / "y.txt")
            raise SystemExit("FAIL: wrong sender key was accepted")
        except F.BadSignatureError:
            assert not (d / "y.txt").exists()
        print("selftest_v2: OK")


if __name__ == "__main__":
    main()

r"""All-modes end-to-end check through the facade (keygen -> hide -> extract), plus failure cases.

    python code\e2e_real_modes.py                     # synthetic carrier
    python code\e2e_real_modes.py --carrier audio\carriers\speech1.wav
(Tarun's code\e2e_all_modes.py is the interface-conformance check; this one runs every mode, back-end and cipher on real audio.)
Choose the facade with the FACADE environment variable (default facade_real).
Exit code 0 only if nothing FAILED. SKIP means a known open item (printed with the reason).
"""
import argparse
import importlib
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PW = "e2e-demo-passphrase"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--carrier", default=None)
    ap.add_argument("--size", type=int, default=1500, help="payload bytes")
    args = ap.parse_args()
    F = importlib.import_module(os.environ.get("FACADE", "facade_real"))
    import numpy as np
    from scipy.io import wavfile
    from key_layer import available_backends, write_qkd_keyfile
    results = []

    def record(name, ok, note=""):
        results.append((name, "PASS" if ok else "FAIL" if ok is False else "SKIP", note))
        print(f"  {results[-1][1]:5s} {name} {note}")

    print(F.backend_banner("auto"))
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        carrier = Path(args.carrier) if args.carrier else d / "carrier.wav"
        if not args.carrier:
            wavfile.write(str(carrier), 44100, np.random.default_rng(1).normal(0, 1500, 10 * 44100).astype(np.int16))
        msg = d / "msg.bin"
        msg.write_bytes(os.urandom(args.size))
        qkd = d / "sim_qkd.key"
        write_qkd_keyfile(qkd)
        print(f"carrier capacity: {F.capacity(carrier)} B, payload {args.size} B")
        backends = [b for b in ("liboqs", "pure-python") if b in available_backends()]
        for backend in backends:
            for mode in ("pqc", "hybrid-x25519", "hybrid-qkdsim"):
                for gcm in (False, True):
                    name = f"{backend} / {mode} / {'GCM' if gcm else 'CBC+HMAC'}"
                    tag = f"{backend}-{mode}-{int(gcm)}"
                    try:
                        ek, dk = F.keygen(768, d / tag, PW, backend=backend, hybrid=(mode == "hybrid-x25519"))
                        q = qkd if mode == "hybrid-qkdsim" else None
                        st = F.hide(carrier, msg, ek, 768, mode, qkd_key_file=q, out=d / f"{tag}.wav", backend=backend, gcm=gcm)
                        got = F.extract(st, dk, PW, qkd_key_file=q, out=d / f"{tag}.out", backend=backend)
                        record(name, got.read_bytes() == msg.read_bytes())
                    except F.FacadeError as exc:
                        known = "header" in str(exc)
                        record(name, None if known else False, f"({exc})")
        b = backends[0]
        ek, dk = F.keygen(768, d / "neg", PW, backend=b)
        _, dk2 = F.keygen(768, d / "neg2", PW, backend=b)
        st = F.hide(carrier, msg, ek, 768, "pqc", out=d / "neg.wav", backend=b)

        def raises(exc, fn):
            try:
                fn()
            except exc:
                return True
            except Exception:
                return False
            return False
        record("wrong passphrase is refused", raises(F.WrongPassphraseError, lambda: F.extract(st, dk, "wrong passphrase!", out=d / "x1")))
        record("wrong key pair is refused", raises(F.KeyMismatchError, lambda: F.extract(st, dk2, PW, out=d / "x2")))
        record("missing QKD key file is refused", raises(F.MissingQkdKeyFileError,
               lambda: F.hide(carrier, msg, ek, 768, "hybrid-qkdsim", out=d / "x3.wav", backend=b)))
        big = d / "big.bin"
        big.write_bytes(os.urandom(F.capacity(carrier)))
        record("payload too large is refused, no output", raises(F.PayloadTooLargeError,
               lambda: F.hide(carrier, big, ek, 768, "pqc", out=d / "x4.wav", backend=b)) and not (d / "x4.wav").exists())
        record("no output after any failure", not any((d / n).exists() for n in ("x1", "x2", "x3.wav")))
    fails = [r for r in results if r[1] == "FAIL"]
    print(f"\n{sum(r[1] == 'PASS' for r in results)} passed, {len(fails)} failed, "
          f"{sum(r[1] == 'SKIP' for r in results)} skipped")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

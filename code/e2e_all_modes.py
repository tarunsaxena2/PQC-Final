<<<<<<< HEAD
r"""
e2e_all_modes.py - end-to-end check of keygen / hide / extract in all three modes (Week 2 Day 4).

Run from the repo root, venv active:
    python code\e2e_all_modes.py                      (uses facade_mock)
    $env:FACADE = "facade_real"; python code\e2e_all_modes.py     (PowerShell, real facade)
    set FACADE=facade_real && python code\e2e_all_modes.py        (cmd)

Writes results\e2e_report.csv with one row per check and the module owner to tell when a check fails.
Exit code 0 when no check failed (checks that need real crypto are SKIP on the mock).
"""
import csv
=======
r"""All-modes end-to-end check through the facade (keygen -> hide -> extract), plus failure cases.

    python code\e2e_all_modes.py                      # synthetic carrier
    python code\e2e_all_modes.py --carrier audio\carriers\speech1.wav
Choose the facade with the FACADE environment variable (default facade_real).
Exit code 0 only if nothing FAILED. SKIP means a known open item (printed with the reason).
"""
import argparse
>>>>>>> origin/main
import importlib
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
<<<<<<< HEAD
NAME = os.environ.get("FACADE", "facade_mock")
facade = importlib.import_module(NAME)
CLEAN = getattr(facade, "FacadeError", Exception)
IS_MOCK = "mock" in NAME.lower()
MODES = ["pqc", "hybrid-x25519", "hybrid-qkdsim"]
PW = "correct horse"   # test passphrase (at least 8 characters)


class Skip(Exception):
    pass


def fails_cleanly(fn, out_path=None):
    try:
        fn()
    except CLEAN:
        return not (out_path and Path(out_path).exists())
    return False


def run_checks(td):
    td = Path(td)
    carrier = td / "carrier.wav"
    carrier.write_bytes(b"RIFFfake")
    msg = td / "msg.txt"
    msg.write_bytes(b"end to end test payload " * 8)
    empty = td / "empty.bin"
    empty.write_bytes(b"")
    qkd = td / "qkd_sim.key"
    qkd.write_bytes(b"simulation")
    results = []

    def check(cid, owner, text, fn):
        try:
            fn()
            results.append((cid, owner, text, "PASS", ""))
        except Skip as s:
            results.append((cid, owner, text, "SKIP", str(s)))
        except AssertionError as e:
            results.append((cid, owner, text, "FAIL", str(e) or "assertion"))
        except Exception as e:  # a crash is a bug too
            results.append((cid, owner, text, "FAIL", "%s: %s" % (type(e).__name__, e)))

    keys = {}

    def keygen_all():
        for lv in (512, 768, 1024):
            keys[lv] = facade.keygen(lv, td / ("k%d" % lv), PW)
    check("E2E-01", "Vaibhav (key layer)", "keygen at 512 / 768 / 1024", keygen_all)

    def roundtrip(mode, level=768, payload=msg):
        def f():
            q = qkd if mode == "hybrid-qkdsim" else None
            ek, dk = keys[level]
            st = facade.hide(carrier, payload, ek, level, mode, qkd_key_file=q, out=td / ("st_%s_%d.bin" % (mode, level)))
            got = facade.extract(st, dk, PW, qkd_key_file=q, out=td / ("got_%s_%d.bin" % (mode, level)))
            assert Path(got).read_bytes() == Path(payload).read_bytes(), "extracted file differs"
        return f
    for i, mode in enumerate(MODES, 2):
        owner = "Vaibhav (key layer, hybrid)" if mode != "pqc" else "Tarun (facade glue)"
        check("E2E-%02d" % i, owner, "round trip, mode %s, ML-KEM-768" % mode, roundtrip(mode))
    check("E2E-05", "Vaibhav (key layer)", "round trip pqc at 512 and 1024",
          lambda: (roundtrip("pqc", 512)(), roundtrip("pqc", 1024)()))
    check("E2E-06", "Uday (container)", "empty payload round trip", roundtrip("pqc", 768, empty))

    def no_qkd_file():
        ek, dk = keys[768]
        st = facade.hide(carrier, msg, ek, 768, "hybrid-qkdsim", qkd_key_file=qkd, out=td / "q.bin")
        assert fails_cleanly(lambda: facade.extract(st, dk, PW, out=td / "q_out.bin"), td / "q_out.bin"), \
            "extract without the QKD key file did not fail cleanly"
    check("E2E-07", "Uday (container, T11)", "hybrid-qkdsim extract without key file fails cleanly", no_qkd_file)

    def wrong_dk():
        ek, _ = keys[768]
        _, other = facade.keygen(768, td / "other", PW)
        st = facade.hide(carrier, msg, ek, 768, "pqc", out=td / "w.bin")
        assert fails_cleanly(lambda: facade.extract(st, other, PW, out=td / "w_out.bin"), td / "w_out.bin"), \
            "wrong dk did not fail cleanly or left an output file"
    check("E2E-08", "Uday (container, T11)", "wrong dk fails cleanly, no output file", wrong_dk)

    def too_large():
        big = td / "big.bin"
        big.write_bytes(b"x" * 2_000_000)
        ek, _ = keys[768]
        target = td / "big_out.bin"
        assert fails_cleanly(lambda: facade.hide(carrier, big, ek, 768, "pqc", out=target), target), \
            "payload too large did not fail cleanly or left a partial output"
    check("E2E-09", "Yatharth (audio, T10)", "payload too large: error, no partial output", too_large)

    def tamper():
        if IS_MOCK:
            raise Skip("mock has no MAC")
        ek, dk = keys[768]
        st = Path(facade.hide(carrier, msg, ek, 768, "pqc", out=td / "t.bin"))
        data = bytearray(st.read_bytes())
        data[len(data) // 2] ^= 0x01
        st.write_bytes(bytes(data))
        assert fails_cleanly(lambda: facade.extract(st, dk, PW, out=td / "t_out.bin"), td / "t_out.bin"), \
            "a flipped bit was not detected"
    check("E2E-10", "Uday (container, T6)", "one flipped bit is rejected", tamper)

    def weak_passphrase():
        assert fails_cleanly(lambda: facade.keygen(768, td / "weak", "short")), \
            "a passphrase shorter than 8 characters was accepted"
        assert not (td / "weak" / "dk_768.bin").exists(), "a key file was written for a weak passphrase"
    check("E2E-11", "Vaibhav (key layer)", "passphrase shorter than 8 characters is rejected", weak_passphrase)

    def wrong_passphrase():
        ek, dk = keys[768]
        st = facade.hide(carrier, msg, ek, 768, "pqc", out=td / "pp.bin")
        assert fails_cleanly(lambda: facade.extract(st, dk, "not the passphrase", out=td / "pp_out.bin"), td / "pp_out.bin"), \
            "wrong passphrase did not fail cleanly or left an output file"
    check("E2E-12", "Vaibhav (key layer, dk storage)", "wrong passphrase fails cleanly, no output file", wrong_passphrase)

    def header_levels():
        lv = getattr(facade, "LEVEL_TO_HEADER", None)
        assert lv == {512: 1, 768: 2, 1024: 3}, "level to header mapping is missing or wrong: %r" % (lv,)
    check("E2E-13", "Tarun (facade glue)", "level 512/768/1024 maps to header 1/2/3 in one place", header_levels)
    return results


def main():
    with tempfile.TemporaryDirectory() as td:
        results = run_checks(td)
    Path("results").mkdir(exist_ok=True)
    with open(Path("results") / "e2e_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "owner_if_fail", "check", "result", "detail"])
        w.writerows(results)
    for r in results:
        print("%-8s %-5s %s %s" % (r[0], r[3], r[2], ("- " + r[4]) if r[4] else ""))
    failed = [r for r in results if r[3] == "FAIL"]
    print("\nfacade: %s | %d checks, %d failed -> results\\e2e_report.csv" % (NAME, len(results), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
=======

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
>>>>>>> origin/main

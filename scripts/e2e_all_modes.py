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
import importlib
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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

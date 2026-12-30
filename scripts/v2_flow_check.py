r"""v2 flow check: runs the real command-line tool end to end and checks the results and exit codes.

    python scripts\v2_flow_check.py                      # uses python code\tool_cli_v2.py --container v2
    python scripts\v2_flow_check.py --exe dist\pqc_stego_v2.exe   # checks the built exe instead (adjust the name)

Uses a synthetic 20 s, 44.1 kHz, mono clip and throw-away keys in a temporary folder (passphrases are test values, not stored).
Checks: signed round trip with pinned sender, wrong passphrase (4), wrong pinned sender (3), missing ct file (5),
bad carrier (6), payload too large (7), --ecc round trip. The ECC noise test is informational only.
Not a timing or benchmark run. Exits 0 when every check passes.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PASS_A, PASS_S = "flowcheck-pass-1", "flowcheck-sign-1"
results = []


STEGO_KEY = []                                            # F-11: the pair's stego key, set in main()


def run(cmd, env_extra=None):
    if ("hide" in cmd or "extract" in cmd) and "--stego-key" not in cmd and STEGO_KEY:
        cmd = cmd + ["--stego-key", STEGO_KEY[0]]
    env = dict(os.environ, PQC_STEGO_PASSPHRASE=PASS_A, PQC_STEGO_SIGN_PASSPHRASE=PASS_S, PYTHONWARNINGS="ignore")
    env.update(env_extra or {})
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=900)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else "   -> " + detail[-300:]))


def write_wav(path, seconds=45, channels=1, width=2, rate=44100):
    import random
    rnd = random.Random(1)
    n = seconds * rate * channels
    if width == 2:
        data = b"".join(int(rnd.gauss(0, 3000)).to_bytes(2, "little", signed=True) for _ in range(n))
    else:
        data = bytes(rnd.randrange(80, 170) for _ in range(n))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=None, help="path to the built exe; default: python code\\tool_cli_v2.py")
    a = ap.parse_args()
    base = [a.exe] if a.exe else [sys.executable, str(ROOT / "code" / "tool_cli_v2.py")]
    cli = base + ["--container", "v2"]
    tmp = Path(tempfile.mkdtemp(prefix="v2flow_"))
    try:
        sys.path.insert(0, str(ROOT / "code"))
        from key_layer.stego_key import write_stego_key
        STEGO_KEY.append(str(write_stego_key(tmp / "pair.key")))
        write_stego_key(tmp / "other.key")
        write_wav(tmp / "c.wav")
        write_wav(tmp / "stereo.wav", seconds=2, channels=2)
        (tmp / "s.txt").write_text("hello-secret", encoding="utf-8")
        (tmp / "big.bin").write_bytes(os.urandom(60000))
        rc, out = run(cli + ["keygen", "--out", str(tmp / "rx")])
        ek, dk = next((tmp / "rx").glob("*.ek"), None), next((tmp / "rx").glob("*.dk.enc"), None)
        check("keygen", rc == 0 and ek and dk, out)
        fps = {}
        for who in ("alice", "mallory"):
            rc, out = run(cli + ["sign-keygen", "--out", str(tmp / "tx"), "--name", who])
            m = re.search(r"Fingerprint:\s*([0-9a-f-]+)", out)
            fps[who] = m.group(1) if m else ""
            check("sign-keygen " + who, rc == 0 and fps[who], out)
        rc, out = run(cli + ["pin-add", "--store", str(tmp / "pins.json"), "--name", "alice",
                             "--vk", str(tmp / "tx" / "alice.sigvk"), "--fingerprint", fps["alice"]])
        check("pin-add alice", rc == 0, out)
        rc, out = run(cli + ["sign-keygen", "--out", str(tmp / "rx"), "--name", "bob"])
        m = re.search(r"Fingerprint:\s*([0-9a-f-]+)", out)
        check("receiver identity key", rc == 0 and m, out)
        rc, out = run(cli + ["pin-add", "--store", str(tmp / "rpins.json"), "--name", "bob",
                             "--vk", str(tmp / "rx" / "bob.sigvk"), "--fingerprint", m.group(1) if m else ""])
        check("pin-add bob", rc == 0, out)
        rc, out = run(cli + ["sign-ek", "--ek", str(ek), "--sign", str(tmp / "rx" / "bob.sigsk.enc")])
        check("sign-ek", rc == 0, out)
        h = ["hide", "--receiver-pins", str(tmp / "rpins.json"), "--receiver", "bob", "--carrier", str(tmp / "c.wav"), "--file", str(tmp / "s.txt"), "--ek", str(ek)]
        x = ["extract", "--dk", str(dk), "--ek", str(ek), "--ct-file", str(tmp / "ct.bin")]
        pin = ["--pin-store", str(tmp / "pins.json"), "--sender", "alice"]      # v9: always required in v2
        sign = ["--sign", str(tmp / "tx" / "alice.sigsk.enc")]
        rc, out = run(cli + h + ["--sign", str(tmp / "tx" / "alice.sigsk.enc"), "--ct-file", str(tmp / "ct.bin"), "--out", str(tmp / "st.wav")])
        check("hide (signed, ct-file)", rc == 0, out)
        rc, out = run(cli + x + ["--stego", str(tmp / "st.wav"), "--verify", "--pin-store", str(tmp / "pins.json"),
                                 "--sender", "alice", "--out", str(tmp / "o.txt")])
        same = (tmp / "o.txt").is_file() and (tmp / "o.txt").read_bytes() == (tmp / "s.txt").read_bytes()
        check("extract + signature VALID + file identical", rc == 0 and same and "VALID" in out, out)
        rc, out = run(cli + x + pin + ["--stego", str(tmp / "st.wav"), "--out", str(tmp / "o2.txt")], {"PQC_STEGO_PASSPHRASE": "wrong-pass-99"})
        check("wrong passphrase -> exit 4, no output file", rc == 4 and not (tmp / "o2.txt").exists(), out)
        rc, out = run(cli + h + ["--sign", str(tmp / "tx" / "mallory.sigsk.enc"), "--ct-file", str(tmp / "ct2.bin"), "--out", str(tmp / "st2.wav")])
        rc2, out2 = run(cli + ["extract", "--dk", str(dk), "--ek", str(ek), "--ct-file", str(tmp / "ct2.bin"), "--stego", str(tmp / "st2.wav"),
                               "--verify", "--pin-store", str(tmp / "pins.json"), "--sender", "alice", "--out", str(tmp / "o3.txt")])
        check("signed by someone else -> exit 3, no output file", rc == 0 and rc2 == 3 and not (tmp / "o3.txt").exists(), out + out2)
        rc, out = run(cli + x[:-1] + [str(tmp / "missing.bin")] + pin + ["--stego", str(tmp / "st.wav"), "--out", str(tmp / "o4.txt")])
        check("missing ct file -> exit 5", rc == 5, out)
        rc, out = run(cli + ["hide", "--receiver-pins", str(tmp / "rpins.json"), "--receiver", "bob", "--carrier", str(tmp / "stereo.wav"), "--file", str(tmp / "s.txt"), "--ek", str(ek)] + sign + [
                             "--ct-file", str(tmp / "ct5.bin"), "--out", str(tmp / "st5.wav")])
        check("stereo carrier -> exit 6", rc == 6, out)
        rc, out = run(cli + ["hide", "--receiver-pins", str(tmp / "rpins.json"), "--receiver", "bob", "--carrier", str(tmp / "c.wav"), "--file", str(tmp / "big.bin"), "--ek", str(ek)] + sign + [
                             "--ct-file", str(tmp / "ct6.bin"), "--out", str(tmp / "st6.wav")])
        check("payload too large -> exit 7", rc == 7, out)
        rc, out = run(cli + h + sign + ["--ecc", "--ct-file", str(tmp / "ct7.bin"), "--out", str(tmp / "st7.wav")])
        check("hide --ecc", rc == 0, out)
        rc, out = run(cli + ["extract", "--dk", str(dk), "--ek", str(ek), "--ct-file", str(tmp / "ct7.bin"), "--stego", str(tmp / "st7.wav")] + pin + [
                             "--ecc", "--out", str(tmp / "o7.txt")])
        check("extract --ecc, file identical", rc == 0 and (tmp / "o7.txt").is_file() and
              (tmp / "o7.txt").read_bytes() == (tmp / "s.txt").read_bytes(), out)
        rc, out = run(cli + ["extract", "--dk", str(dk), "--ek", str(ek), "--ct-file", str(tmp / "ct7.bin"), "--stego", str(tmp / "st7.wav")] + pin + [
                             "--out", str(tmp / "o8.txt"), "--stego-key", str(tmp / "other.key")])
        check("wrong stego key -> exit 6, no output", rc == 6 and not (tmp / "o8.txt").exists(), out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = results.count(False)
    print("\n%d checks, %d failed" % (len(results), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

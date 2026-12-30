"""Week 6 (v9) D4: attack the command-line tool. Owner: Vaibhav Gautam.

    python tools/v9_redteam_d4.py            prints PASS / FINDING lines, writes results/vaibhav/v9/redteam_d4.txt
Uses throw-away keys and a synthetic clip in a temporary folder. Not a timing run.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "code" / "tool_cli_v2.py")]
PW, SPW, SECRET = "redteam-pass-phrase", "redteam-sign-phrase", "TOP-SECRET-PAYLOAD-7731"
lines, outputs = [], []


def run(*args, env=None):
    if ("hide" in args or "extract" in args) and STEGO_KEY:
        args = (*args, "--stego-key", STEGO_KEY[0])
    e = {**os.environ, "PQC_STEGO_PASSPHRASE": PW, "PQC_STEGO_SIGN_PASSPHRASE": SPW, **(env or {})}
    r = subprocess.run(CLI + [str(a) for a in args], capture_output=True, text=True, env=e, timeout=600)
    text = r.stdout + r.stderr
    outputs.append(text)
    return r.returncode, text


STEGO_KEY = []


def check(name, ok, detail=""):
    lines.append(("PASS     " if ok else "FINDING  ") + name + ("" if ok else "  -> " + detail.strip()[-200:]))
    print(lines[-1])


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        t = np.arange(44100 * 45)
        audio = 6000 * np.sin(t / 7.0) + np.random.default_rng(3).normal(0, 300, t.size)
        wavfile.write(str(d / "c.wav"), 44100, audio.astype(np.int16))
        (d / "m.txt").write_text(SECRET, encoding="utf-8")
        sys.path.insert(0, str(ROOT / "code"))
        from key_layer.stego_key import write_stego_key
        STEGO_KEY[:] = [str(write_stego_key(d / "pair.key"))]
        for who in ("bob", "mallory"):
            run("keygen", "--out", d / who)
        ek = {w: next((d / w).glob("*.ek")) for w in ("bob", "mallory")}
        dk = next((d / "bob").glob("*.dk.enc"))
        for who in ("bob", "mallory", "alice"):
            _, out = run("sign-keygen", "--out", d / who, "--name", who)
            fp = re.search(r"Fingerprint:\s*([0-9a-f-]+)", out).group(1)
            if who != "mallory":
                run("pin-add", "--store", d / f"{who}_pins.json", "--name", who, "--vk",
                    d / who / f"{who}.sigvk", "--fingerprint", fp)
        run("sign-ek", "--ek", ek["bob"], "--sign", d / "bob" / "bob.sigsk.enc")
        run("sign-ek", "--ek", ek["mallory"], "--sign", d / "mallory" / "mallory.sigsk.enc")

        def hide(key, out, *extra):
            return run("hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", key, "--out", d / out,
                       "--sign", d / "alice" / "alice.sigsk.enc", *extra)
        pins = ["--receiver-pins", d / "bob_pins.json", "--receiver", "bob"]
        rc, out = hide(ek["bob"], "s.wav", *pins)
        check("genuine hide works", rc == 0, out)
        rc, out = hide(ek["mallory"], "a1.wav", *pins)
        check("swapped receiver key is refused, no file", rc == 4 and not (d / "a1.wav").exists(), out)
        sig = Path(str(ek["bob"]) + ".sig")
        rc, out = hide(ek["mallory"], "a2.wav", *pins, "--ek-sig", sig)
        check("swapped key with the real signature is refused", rc == 4 and not (d / "a2.wav").exists(), out)
        rc, out = hide(ek["bob"], "a3.wav")
        check("hide without receiver check is refused", rc == 2 and not (d / "a3.wav").exists(), out)
        x = ["--dk", dk, "--ek", ek["bob"], "--pin-store", d / "alice_pins.json", "--sender", "alice"]
        rc, out = run("extract", "--stego", d / "s.wav", *x, "--out", d / "o.txt")
        check("genuine extract works", rc == 0 and (d / "o.txt").read_text() == SECRET, out)
        rc, out = run("extract", "--stego", d / "c.wav", *x, "--out", d / "a4.txt")
        check("clean audio gives a clean error", rc in (4, 6) and "Traceback" not in out, out)
        run("--container", "v1", "hide", "--carrier", d / "c.wav", "--file", d / "m.txt", "--ek", ek["bob"],
            "--mode", "hybrid-x25519", "--out", d / "v1.wav")
        rc, out = run("extract", "--stego", d / "v1.wav", *x, "--out", d / "a5.txt")
        check("old v1 file is not accepted by v2", rc != 0 and not (d / "a5.txt").exists() and "Traceback" not in out, out)
        rc, out = run("extract", "--stego", d / "s.wav", "--dk", dk, "--ek", ek["bob"], "--out", d / "a6.txt")
        check("extract without pinned sender is refused", rc == 2 and not (d / "a6.txt").exists(), out)
        rc, out = run("keygen", "--out", d / "short", env={"PQC_STEGO_PASSPHRASE": "eleven-char"})
        check("11-character passphrase refused at keygen", rc != 0 and not list((d / "short").glob("*.dk.enc"))
              and "Traceback" not in out, out)
        log = "".join(outputs)
        check("no passphrase or payload in any console output", not any(s in log for s in (PW, SPW, SECRET)))
    findings = sum(line.startswith("FINDING") for line in lines)
    out_dir = ROOT / "results" / "vaibhav" / "v9"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "redteam_d4.txt").write_text("\n".join(lines) + f"\n{len(lines)} checks, {findings} findings\n",
                                            encoding="utf-8")
    print(f"{len(lines)} checks, {findings} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

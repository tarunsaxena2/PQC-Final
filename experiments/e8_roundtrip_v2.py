r"""E8 for the SHIPPED container v2 (Week 5, D3): hide / extract round trip, overhead, timing and failure behaviour.

    python experiments\e8_roundtrip_v2.py --out results\v2\raw\e8_r1.csv

Why this script exists: experiments\e8_roundtrip.py measures container v1 through experiments\adapter.py, which is an unfilled
template, and it writes no timing and no 'level' column, which tools\v2_timing_window.py needs for its medians. This script calls the
real v2 facade (code\facade_cv2.py): AES-256-GCM, no magic, signature inside the sealed block, sender key pinned.

Per clip, mode (pqc, hybrid-x25519, hybrid-qkdsim), signed or unsigned and payload size it records:
  overhead_B (container bytes added: key blob + sealed block - payload) and its share of the clip capacity,
  hide_ms_mean / extract_ms_mean (mean of --reps repeats; includes unlocking the passphrase-protected key files with scrypt),
  roundtrip_identical, wrong_key, damaged_wav, no_qkd_key_file (hybrid-qkdsim only), wrong_sender (signed only).
Failures are recorded by exception CLASS NAME only: no keys, passphrases or payloads are written. Test passphrases are fixed test values.
"""
import argparse
import csv
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

import facade_cv2 as F2  # noqa: E402
import facade_real as F  # noqa: E402
import facade_v2 as R  # noqa: E402
import container_v2 as C2  # noqa: E402
from container_header import LEVEL_OF  # noqa: E402
from key_layer.sender_auth import signature_size  # noqa: E402
from key_layer import write_qkd_keyfile  # noqa: E402

MODES = ["pqc", "hybrid-x25519", "hybrid-qkdsim"]
LEVEL = 768
PW = "e8-test-passphrase-only"          # fixed test value for key files made inside this script
CIPHER = "AES-256-GCM (v2)"


def damage(src, dst, rng, n=300):
    """Heavy random damage to samples of a copy of the stego WAV (tamper at the file level)."""
    sr, x = wavfile.read(src)
    x = x.copy()
    idx = rng.choice(len(x), size=min(n, len(x)), replace=False)
    x[idx] ^= 0x4000
    wavfile.write(dst, sr, x)


def attempt(fn):
    """('ok', result) or ('fail', exception class name)."""
    try:
        return "ok", fn()
    except Exception as exc:                 # noqa: BLE001 - every failure is classified
        return "fail", type(exc).__name__


def ms(fn, reps):
    t = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        t.append((time.perf_counter() - t0) * 1e3)
    return sum(t) / len(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", default=str(ROOT / "audio" / "carriers"))
    ap.add_argument("--sizes", type=int, nargs="+", default=[1024, 4096, 8192, 16384])
    ap.add_argument("--clips-limit", type=int, default=2)
    ap.add_argument("--reps", type=int, default=3, help="repeats inside one run for the timing columns")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--out", default=str(ROOT / "results" / "e8_roundtrip_v2.csv"))
    a = ap.parse_args(argv)

    clips = sorted(Path(a.clips).glob("*.wav"))[: a.clips_limit]
    if not clips:
        raise SystemExit("no WAV clips found in " + a.clips)
    rng = np.random.default_rng(a.seed)
    can_sign = F2.sig_available()
    tmp = Path(tempfile.mkdtemp(prefix="e8v2_"))
    try:
        plain, plain_wrong = R.keygen(LEVEL, tmp / "plain", PW, backend=a.backend, hybrid=False), R.keygen(LEVEL, tmp / "plain_w", PW, backend=a.backend, hybrid=False)
        hyb, hyb_wrong = R.keygen(LEVEL, tmp / "hyb", PW, backend=a.backend, hybrid=True), R.keygen(LEVEL, tmp / "hyb_w", PW, backend=a.backend, hybrid=True)
        qkd = tmp / "qkd_sim_key.bin"
        write_qkd_keyfile(qkd)
        pins_ok, pins_bad = tmp / "pins_ok.json", tmp / "pins_bad.json"
        sign_sk = None
        if can_sign:
            alice = F2.sign_keygen_info(tmp / "sign", PW, name="alice")
            mallory = F2.sign_keygen_info(tmp / "sign", PW, name="mallory")
            F2.pin_add(pins_ok, "alice", alice["vk_path"], alice["fingerprint"])
            F2.pin_add(pins_bad, "alice", mallory["vk_path"], mallory["fingerprint"])   # the wrong key is pinned under the name alice
            sign_sk = alice["sk_path"]
        info_b = F.active_backend_info(a.backend)
        backend_label = info_b.get("label", str(info_b)) if isinstance(info_b, dict) else str(info_b)
        rows = []
        for clip in clips:
            cap = F.capacity(clip)
            for mode in MODES:
                (ek, dk), (ek_w, dk_w) = (hyb, hyb_wrong) if mode == "hybrid-x25519" else (plain, plain_wrong)
                kf = qkd if mode == "hybrid-qkdsim" else None
                for signed in ([False, True] if can_sign else [False]):
                    limit = F2.max_payload_bytes(clip, LEVEL, mode, signed=signed)
                    for n in a.sizes:
                        if n > limit:
                            continue
                        msg, stego, out = tmp / "m.bin", tmp / "stego.wav", tmp / "got.bin"
                        payload = rng.bytes(n)
                        msg.write_bytes(payload)
                        hide_kw = dict(qkd_key_file=kf, out=stego, backend=a.backend)
                        if signed:
                            hide_kw.update(sign_key=sign_sk, sign_passphrase=PW)
                        ext_kw = dict(qkd_key_file=kf, backend=a.backend)
                        if signed:
                            ext_kw.update(verify=True, pin_store=pins_ok, sender="alice")

                        def do_hide():
                            F2.hide(clip, msg, ek, LEVEL, mode, **hide_kw)

                        def do_extract(dk_=dk, ek_=ek, **over):
                            if out.exists():
                                out.unlink()
                            kw = dict(ext_kw, **over)
                            return F2.extract(stego, dk_, PW, out=out, ek=ek_, **kw)

                        hide_ms = ms(do_hide, a.reps)
                        extract_ms = ms(do_extract, a.reps)
                        s, _ = attempt(do_extract)
                        roundtrip = (s == "ok" and out.read_bytes() == payload)

                        def classify(fn):
                            if out.exists():
                                out.unlink()
                            st, res = attempt(fn)
                            if st == "ok":
                                return "WRONG_BYTES" if (out.exists() and out.read_bytes() != payload) else "correct_file"
                            leak = "+OUTPUT_FILE_LEFT" if out.exists() else ""
                            return "clean_fail:" + res + leak

                        wrong_key = classify(lambda: do_extract(dk_w, ek_w))
                        wrong_key = "WRONG_BYTES" if wrong_key == "correct_file" else wrong_key
                        bad = tmp / "stego_damaged.wav"
                        damage(stego, bad, rng)
                        good_stego = stego
                        stego = bad
                        damaged = classify(do_extract)
                        stego = good_stego
                        nokey = classify(lambda: do_extract(qkd_key_file=None)) if mode == "hybrid-qkdsim" else "n/a"
                        wrong_sender = classify(lambda: do_extract(pin_store=pins_bad)) if signed else "n/a"

                        # container bytes added to the payload: key blob + sealed block (nonce, tag, inner header, signature)
                        over = C2.blob_len(LEVEL_OF[LEVEL]) + C2.sealed_len_for(signature_size() if signed else 0, 0)
                        rows.append({
                            "clip": clip.name, "backend": backend_label, "container": "v2", "mode": mode, "cipher": CIPHER,
                            "signed": "yes" if signed else "no", "level": LEVEL, "payload_B": n, "overhead_B": over,
                            "overhead_pct_of_capacity": round(100 * over / cap, 2),
                            "hide_ms_mean": round(hide_ms, 3), "extract_ms_mean": round(extract_ms, 3),
                            "roundtrip_identical": roundtrip, "wrong_key": wrong_key, "damaged_wav": damaged,
                            "no_qkd_key_file": nokey, "wrong_sender": wrong_sender, "seed": a.seed})
                        r = rows[-1]
                        print(r["mode"], r["signed"], n, r["roundtrip_identical"], r["wrong_key"], r["damaged_wav"], r["no_qkd_key_file"], r["wrong_sender"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:        # no keys, secrets or payloads are written
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad_rows = [r for r in rows if not r["roundtrip_identical"] or any(
        k in (r["wrong_key"] + r["damaged_wav"] + r["no_qkd_key_file"] + r["wrong_sender"]) for k in ("WRONG_BYTES", "OUTPUT_FILE_LEFT", "correct_file"))]
    print(f"\n{len(rows)} cases, {len(bad_rows)} problem cases, written {a.out}")


if __name__ == "__main__":
    main()

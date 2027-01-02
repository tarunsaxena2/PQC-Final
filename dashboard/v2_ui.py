"""Page "Hide and extract": the shipped tool path (newest container format), through code/facade_cv2.py.
Keys, optional ML-DSA-65 signature with a pinned sender, optional Reed-Solomon ECC, optional separate ciphertext file,
hide, extract with verification, quality numbers, and attack tests that show which exit code each failure gets.
"""
import hashlib
import time
from pathlib import Path

import numpy as np
import streamlit as st
from scipy.io import wavfile

import backend_pick as BP
import metrics as M
import pipeline as P
import style as UI

import facade_cv2 as F2  # noqa: E402
from key_layer import write_qkd_keyfile  # noqa: E402
from key_layer.stego_key import write_stego_key  # noqa: E402
from key_layer.sender_auth import available as sig_available, signature_size  # noqa: E402

ROOT = P.ROOT
MAX_MB = 10
EXIT_TEXT = {0: "ok", 1: "cancelled", 2: "usage or other error", 3: "bad signature", 4: "wrong key or passphrase",
             5: "missing or bad side file", 6: "bad carrier, audio or stego file", 7: "payload too large"}
KEM_CT = {512: 768, 768: 1088, 1024: 1568}


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def code_of(exc):
    return F2.R.exit_code_for(exc)


def timed(fn, *a, **k):
    t = time.perf_counter()
    r = fn(*a, **k)
    return r, (time.perf_counter() - t) * 1e3


def attack(name, expect, fn):
    """Run one failing extract; show the exit code the command-line tool would return."""
    try:
        fn()
        return {"Attack": name, "Expected": expect, "Result": "NOT REFUSED", "Exit code": 0, "OK": False}
    except Exception as exc:
        c = code_of(exc)
        return {"Attack": name, "Expected": expect, "Result": "%s (%s)" % (type(exc).__name__, EXIT_TEXT.get(c, "?")),
                "Exit code": c, "OK": True}


def settings():
    backend, levels = BP.pick("v2_backend")
    c = st.columns(2)
    level = c[0].selectbox("ML-KEM level", [l for l in (768, 512, 1024) if l in levels], key="v2_level")
    modes = ["pqc", "hybrid-x25519", "hybrid-qkdsim"] if level == 768 else ["pqc", "hybrid-qkdsim"]
    mode = c[1].selectbox("Mode", modes, key="v2_mode",
                          help="hybrid-x25519 = X25519 + ML-KEM-768. hybrid-qkdsim uses a SIMULATED QKD key: not quantum security.")
    sign, ecc = True, True        # always signed; error correction is built into v3
    c2 = st.columns(2)
    ctf = c2[0].checkbox("Keep KEM ciphertext out of the audio (--ct-file)", value=False, key="v2_ct",
                         help="The real ciphertext goes into a separate file; random bytes take its place in the audio.")
    if not sig_available():
        c2[1].caption("ML-DSA-65 not available on this liboqs build.")
    return backend, level, mode, sign, ecc, ctf


def inputs(work):
    up = st.file_uploader("Upload a WAV (16-bit mono PCM, up to %d MB)" % MAX_MB, type=["wav"], key="v2_up")
    samples = sorted((ROOT / "audio" / "carriers").glob("*.wav"))
    pick = st.selectbox("or use a 60 s demo clip", [p.name for p in samples if p.name == "music1.wav"], disabled=up is not None, key="v2_pick")
    carrier = None
    if up is not None:
        if up.size > MAX_MB * 1024 * 1024:
            st.error("File is larger than %d MB." % MAX_MB)
        else:
            carrier = work / "v2_carrier.wav"
            carrier.write_bytes(up.getvalue())
    elif samples:
        carrier = ROOT / "audio" / "carriers" / pick
        if pick.startswith("music"):          # 20 s clips are too short for the 10 % limit: join three
            carrier = work / "v2_demo60.wav"
            parts = [wavfile.read(str(ROOT / "audio" / "carriers" / ("music%d.wav" % i))) for i in (1, 2, 3)]
            wavfile.write(str(carrier), parts[0][0], np.concatenate([x for _, x in parts]))
    what = st.radio("Hide", ["Text message", "File"], horizontal=True, key="v2_what")
    if what == "File":
        f = st.file_uploader("File to hide", key="v2_secret")
        data = f.getvalue() if f else b""
        name = Path(f.name).name if f else None
    else:
        data = st.text_area("Secret message", "Hello, this is a secret message.", key="v2_text").encode()
        name = None
    return carrier, data, name


def capacity_panel(carrier, level, mode, sign, ecc, size):
    try:
        raw = F2.capacity(carrier)
        room = F2.max_payload_bytes(carrier, level, mode, signed=True, stego_key=bytes(32))
    except F2.FacadeError as exc:
        st.error(str(exc))
        return False
    ct = KEM_CT[level]
    over = ct + 98 + signature_size()
    UI.cards([("Raw capacity", "{:,} B".format(raw), "all of the clip", UI.BLUE),
              ("Allowed (10 % limit)", "{:,} B".format(int(raw * 0.1)), "provisional policy", UI.TEAL),
              ("Largest payload", "{:,} B".format(room), "with the settings above", UI.MAGENTA),
              ("Container overhead", "%s B" % "{:,}".format(over), "KEM ct %d + 98 + signature %d" % (ct, signature_size()),
               UI.ORANGE)])
    if size > room:
        st.error("Payload is %d B but only %d B fit with these settings." % (size, room))
        return False
    st.caption("Payload %d B of %d B possible." % (size, room))
    return True


def run_all(work, carrier, data, backend, level, mode, sign, ecc, ctf, passphrase, sign_pass):
    d = work / ("v2_run_%d" % int(time.time() * 1000))
    d.mkdir()
    r = {"dir": d, "backend": backend, "level": level, "mode": mode, "sign": sign, "ecc": ecc, "ctf": ctf, "times": {}, "passphrase": passphrase}
    payload = d / "payload.bin"
    payload.write_bytes(data)
    (ek, dk), r["times"]["receiver keygen"] = timed(F2.keygen, level, d, passphrase, backend, mode == "hybrid-x25519")
    r["ek"], r["dk"] = Path(ek), Path(dk)
    qkd = None
    if mode == "hybrid-qkdsim":
        qkd = write_qkd_keyfile(d / "qkd_sim.key")
    r["qkd"] = qkd
    info, r["times"]["sender keygen (ML-DSA)"] = timed(F2.sign_keygen_info, d, sign_pass, "sender")
    store = d / "pins.json"
    F2.pin_add(store, "alice", info["vk_path"], info["fingerprint"])
    r.update(fingerprint=info["fingerprint"], store=store, vk=Path(info["vk_path"]), sk=Path(info["sk_path"]))
    # receiver identity: sign the public key, sender pins it (demo: both sides on one computer)
    bob = F2.sign_keygen_info(d, passphrase, "receiver-id")
    F2.sign_ek(ek, bob["sk_path"], passphrase)
    rpins = d / "receiver_pins.json"
    F2.pin_add(rpins, "bob", bob["vk_path"], bob["fingerprint"])
    write_stego_key(d / "pair.key")
    r["skey"] = F2.load_stego_key(d / "pair.key")
    r["seen_db"] = d / "seen.db"
    kw = {"sign_key": info["sk_path"], "sign_passphrase": sign_pass, "receiver_pins": rpins,
          "receiver": "bob", "stego_key": r["skey"]}
    r["ct_path"] = d / "ciphertext.ct" if ctf else None
    h, r["times"]["hide"] = timed(F2.hide, carrier, payload, ek, level, mode, qkd_key_file=qkd, out=d / "stego.wav",
                                  ct_file=r["ct_path"], backend=backend, **kw)
    r["stego"] = Path(h.stego)
    e, r["times"]["extract"] = timed(F2.extract, r["stego"], dk, passphrase, qkd_key_file=qkd, out=d / "recovered.bin",
                                     ct_file=r["ct_path"], ek=ek, backend=backend,
                                     verify=True, pin_store=r["store"], sender="alice", stego_key=r["skey"],
                                     replay_store=r["seen_db"])
    r["recovered"], r["signature"] = Path(e.out), e.signature if hasattr(e, "signature") else str(e[1])
    r["same"] = r["recovered"].read_bytes() == data
    r["carrier"], r["payload_len"] = Path(carrier), len(data)
    return r


def extract_kw(r, **over):
    base = dict(backend=r["backend"], qkd_key_file=r["qkd"], out=r["dir"] / "attack_out.bin", ct_file=r["ct_path"], ek=r["ek"],
                verify=True, pin_store=r["store"], sender="alice", stego_key=r["skey"],
                replay_store=r["dir"] / ("attack_%d.db" % time.time_ns()))
    base.update(over)
    return base


def damage_test(r, bad):
    """A burst of damage must never give WRONG data: the file comes back identical (ECC repaired it, or the burst missed the
    hidden bytes) or the extract is refused."""
    name, exp = "Stego audio damaged (4,000 samples)", "refused, or file identical, never wrong data"
    try:
        e = F2.extract(bad, r["dk"], r["passphrase"], **extract_kw(r))
        same = Path(e.out).read_bytes() == r["recovered"].read_bytes()
        how = ("repaired by ECC" if r["ecc"] else "burst did not touch the hidden bytes") if same else "WRONG DATA"
        return {"Attack": name, "Expected": exp, "Result": "file identical (%s)" % how if same else how,
                "Exit code": 0, "OK": same}
    except Exception as exc:
        c = code_of(exc)
        return {"Attack": name, "Expected": exp, "Result": "%s (%s)" % (type(exc).__name__, EXIT_TEXT.get(c, "?")),
                "Exit code": c, "OK": True}


def attacks(r):
    st.markdown("Each test must be **refused**, except a small damaged burst, which may also come back identical (ECC repair, or it missed the data) but never with wrong data. The exit code is what the command-line tool returns.")
    if not st.button("Run attack tests"):
        return
    d, ex = r["dir"], F2.extract
    rows = [attack("Wrong passphrase", "exit 4", lambda: ex(r["stego"], r["dk"], "wrong-passphrase-123", **extract_kw(r)))]
    # tampered audio: flip the low bits of a block of samples in the middle
    rate, x = wavfile.read(str(r["stego"]))
    y = x.copy()
    mid = len(y) // 3
    y[mid:mid + 4000] ^= 1
    bad = d / "tampered.wav"
    wavfile.write(str(bad), rate, y)
    rows.append(damage_test(r, bad))
    noisy = d / "noisy.wav"
    rng = np.random.default_rng(1)
    wavfile.write(str(noisy), rate, np.clip(x.astype(np.int32) + rng.integers(-2, 3, x.shape), -32768, 32767).astype(x.dtype))
    rows.append(attack("Noise added to the whole file (+-2 LSB)", "refused (plain embedding does not survive noise)",
                       lambda: ex(noisy, r["dk"], r["passphrase"], **extract_kw(r))))
    if r["ctf"]:
        rows.append(attack("Ciphertext file missing", "exit 5", lambda: ex(r["stego"], r["dk"], r["passphrase"],
                                                                           **extract_kw(r, ct_file=d / "nope.ct"))))
        rows.append(attack("No ciphertext file given", "refused (exit 4)",
                           lambda: ex(r["stego"], r["dk"], r["passphrase"], **extract_kw(r, ct_file=None))))
    rows.append(attack("Same file a second time (replay)", "refused (exit 3)",
                       lambda: ex(r["stego"], r["dk"], r["passphrase"], **extract_kw(r, replay_store=r["seen_db"]))))
    rows.append(attack("Wrong stego key", "refused",
                       lambda: ex(r["stego"], r["dk"], r["passphrase"], **extract_kw(r, stego_key=bytes(32)))))
    if r["sign"]:
        sdir = d / "other"
        sdir.mkdir(exist_ok=True)
        info = F2.sign_keygen_info(sdir, "other-sender-pass", "mallory")
        store2 = sdir / "pins.json"
        F2.pin_add(store2, "alice", info["vk_path"], info["fingerprint"])      # pinned key is NOT the real sender's
        rows.append(attack("Wrong sender key pinned", "exit 3", lambda: ex(r["stego"], r["dk"], r["passphrase"],
                                                                         **extract_kw(r, pin_store=store2))))
    if r["qkd"]:
        other = write_qkd_keyfile(d / "other_qkd.key")
        rows.append(attack("Wrong simulated-QKD key", "exit 4", lambda: ex(r["stego"], r["dk"], r["passphrase"],
                                                                         **extract_kw(r, qkd_key_file=other))))
    st.dataframe(rows, hide_index=True, width="stretch")
    if all(x["OK"] for x in rows):
        st.success("All %d attack tests behaved as expected (refused, or identical data back)." % len(rows))
    else:
        st.error("At least one attack was NOT refused. Do not use this build.")


def show(r):
    ok = r["same"]
    (st.success if ok else st.error)("Hidden, extracted and compared: recovered file %s the original. Signature: %s."
                                    % ("equals" if ok else "DIFFERS from", r["signature"]))
    t = r["times"]
    UI.cards([("Technique", r["backend"], "liboqs = headline" if r["backend"] == "liboqs" else "NOT the liboqs result", UI.BLUE if r["backend"] == "liboqs" else UI.ORANGE),
              ("Payload", "{:,} B".format(r["payload_len"]), "sha256 %s…" % sha(r["recovered"].read_bytes()), UI.TEAL),
              ("Hide", "%.0f ms" % t["hide"], "container + embed", UI.BLUE),
              ("Extract", "%.0f ms" % t["extract"], "verify %s" % ("on" if r["sign"] else "off"), UI.MAGENTA),
              ("Setup", "%.0f ms" % sum(v for k, v in t.items() if k not in ("hide", "extract")), "key generation",
               UI.ORANGE)])
    st.caption("Settings: ML-KEM-%d, %s, signature %s, ECC %s, ciphertext %s. Backend: %s"
               % (r["level"], r["mode"], "ML-DSA-65" if r["sign"] else "off", "on" if r["ecc"] else "off",
                  "separate file" if r["ctf"] else "inside the audio", F2.backend_banner(r["backend"])))
    _, a = P.read_wav(r["carrier"])
    _, b = P.read_wav(r["stego"])
    if a.shape == b.shape:
        q = M.all_quality(a, b)
        st.dataframe([{"Measure": k, "Value": round(v, 4) if isinstance(v, float) else v} for k, v in q.items()],
                     hide_index=True, width="stretch")
    c = st.columns(2)
    c[0].audio(r["carrier"].read_bytes(), format="audio/wav")
    c[0].caption("Original")
    c[1].audio(r["stego"].read_bytes(), format="audio/wav")
    c[1].caption("Stego")
    st.markdown("**Files** (temporary)")
    d = st.columns(4)
    d[0].download_button("Stego WAV", r["stego"].read_bytes(), "stego.wav", "audio/wav")
    d[1].download_button("Public key (.ek)", r["ek"].read_bytes(), "receiver.ek")
    d[2].download_button("Secret key (.dk.enc)", r["dk"].read_bytes(), "receiver.dk.enc")
    d[3].download_button("Recovered file", r["recovered"].read_bytes(), "recovered.bin")
    if r["ctf"]:
        d[0].download_button("Ciphertext file", r["ct_path"].read_bytes(), "ciphertext.ct")
    if r["qkd"]:
        d[1].download_button("Simulated-QKD key", Path(r["qkd"]).read_bytes(), "qkd_sim.key")
    if r["sign"]:
        d[2].download_button("Sender public key", r["vk"].read_bytes(), "alice.sigvk")
        d[3].download_button("Pin store", r["store"].read_bytes(), "pins.json")
        st.caption("Sender fingerprint %s. Compare it with the sender over a trusted channel before you pin." % r["fingerprint"])
    with st.expander("Attack tests"):
        attacks(r)


def page():
    st.markdown("### Hide and extract (the shipped tool)")
    st.caption("Same code as the command-line tool: no magic bytes, AES-256-GCM, ML-DSA-65 "
               "signature, secret stego key, replay protection, built-in ECC.")
    work = Path(st.session_state.work)
    backend, level, mode, sign, ecc, ctf = settings()
    carrier, data, name = inputs(work)
    c = st.columns(2)
    passphrase = c[0].text_input("Passphrase for the receiver's secret key (12+ characters)", type="password", key="v2_pass")
    sign_pass = c[1].text_input("Passphrase for the sender's signing key (12+ characters)", type="password", key="v2_spass",
                                disabled=not sign)
    fits = bool(carrier) and capacity_panel(carrier, level, mode, sign, ecc, len(data)) if carrier else False
    ready = fits and data and len(passphrase) >= 12 and (not sign or len(sign_pass) >= 12)
    if not ready and data:
        st.caption("Needs: a clip, a message that fits, passphrases of 12+ characters.")
    if st.button("Hide, extract and check", type="primary", disabled=not ready, key="v2_go"):
        st.session_state.pop("v2_run", None)
        try:
            with st.spinner("Keys, hide, extract, verify..."):
                st.session_state.v2_run = run_all(work, carrier, data, backend, level, mode, sign, ecc, ctf, passphrase, sign_pass)
        except Exception as exc:      # facade messages carry no secrets
            st.error("Failed (exit code %d, %s): %s" % (code_of(exc), EXIT_TEXT.get(code_of(exc), "?"), exc))
    r = st.session_state.get("v2_run")
    if r:
        show(r)

"""Live hide / extract dashboard on the project's own pipeline.

    streamlit run dashboard/stego_app.py
"""
import csv
import hashlib
import io
import tempfile
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import extras_ui as XU
import metrics as M
import pdf_report as PDF
import pipeline as P
import robustness as R
import style as UI

ROOT = P.ROOT
BLUE, GREEN = UI.BLUE, UI.TEAL
MAX_MB = 10
BACKEND = "auto"       # liboqs when it loads
CHANNEL_ERROR = 0.02   # BB84 simulation
NA = "not available"

st.set_page_config(page_title="Post-Quantum Audio Steganography", page_icon="🔐", layout="wide")
UI.header()
if "work" not in st.session_state:
    st.session_state.work = tempfile.mkdtemp(prefix="pqc_dash_")
work = Path(st.session_state.work)

def key_table(rows):
    st.dataframe([{"Key": n, "Taken from": w, "Size (bytes)": z, "Used for": u, "Fingerprint": f}
                  for n, w, z, u, f in rows], hide_index=True, width="stretch")


def sender_keys(t, mode):
    st.subheader("What happened to the keys: sender side")
    st.markdown("**Step 1. Receiver makes a key pair (ML-KEM).**")
    st.write("Public key file: %d bytes, safe to share. Fingerprint `%s`. Its last 32 bytes are %s and start `%s…`"
             % (t["ek_bytes"], t["ek_fp"], "the X25519 public key" if mode == "hybrid-x25519"
                else "ML-KEM's public seed", t["ek_preview"][:32]))
    st.caption("Secrets are never displayed. A fingerprint (start of SHA-256) is enough to check that two sides "
               "hold the same key.")
    i = t["dk_info"]
    if i:
        st.write("Secret key: stored only in encrypted form (`.dk.enc`, %d bytes). The passphrase goes through "
                 "scrypt (n = %d, r = %d, p = %d) with salt `%s` to make the key that locks this file."
                 % (i["bytes"], i["scrypt_n"], i["r"], i["p"], i["salt"]))
    st.markdown("**Step 2. Sender encapsulates to the public key.**")
    st.write("This gives a ciphertext of %d bytes (fingerprint `%s`, starts `%s…`) and a shared secret of %d bytes "
             "(fingerprint `%s`). Only the ciphertext is hidden in the audio header. The secret is never stored or sent."
             % (t["ct_len"], t["ct_fp"], t["ct_preview"][:32], t["ss_len"], t["ss_fp"]))
    st.markdown("**Step 3. HKDF-SHA256 turns the shared secret into 64 bytes, cut into three keys.**")
    if mode == "hybrid-qkdsim":
        st.write("In this mode the simulated-QKD key (file fingerprint `%s`) is mixed in as well." % t["qkd_fp"])
    key_table(t["keys"])
    st.markdown("**Step 4.** The facade overwrites the secret and key block in memory when it finishes "
                "(best effort: Python cannot guarantee it).")


def receiver_keys(t, sender=None):
    st.subheader("What happened to the keys: receiver side")
    h = t.get("header")
    if h:
        st.write("**Step 1.** Read from the audio header (needs no key): ML-KEM-%d, mode `%s`, %s, ciphertext %d bytes "
                 "(fingerprint `%s`), encrypted body %d bytes."
                 % (h["level"], h["mode"], h["cipher"], h["ct_len"], h["ct_fp"], h["body_bytes"]))
    if "ss_fp" not in t:
        st.write("**Step 2 did not happen:** the secret key file was not opened, so no shared secret exists.")
        return
    st.write("**Step 2.** The passphrase opened the secret key file; decapsulation gave a shared secret "
             "with fingerprint `%s`." % t["ss_fp"])
    if "keys" in t:
        st.write("**Step 3.** HKDF rebuilt the three keys:")
        key_table(t["keys"])
    if t.get("mac_checked"):
        st.write("**Step 4.** K_perm located the hidden bits, then the authentication tag was checked before "
                 "the message was released.")
    if sender:
        same = [("Ciphertext", sender["ct_fp"], (h or {}).get("ct_fp")),
                ("Shared secret", sender["ss_fp"], t.get("ss_fp"))]
        same += [(a[0], a[4], b[4]) for a, b in zip(sender["keys"], t.get("keys", []))]
        st.markdown("**Sender against receiver**")
        st.dataframe([{"Item": n, "Sender": a, "Receiver": b, "Match": "yes" if a == b else "NO"}
                      for n, a, b in same], hide_index=True, width="stretch")


def show_message(data, name=None):
    """`name` is set only when the sender hid a file; only then (or for binary content) is a download offered."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff":
        st.image(data, caption="Decrypted image")
    try:
        st.text_area("Decrypted message", data.decode("utf-8"), disabled=True)
    except UnicodeDecodeError:
        st.write("The hidden content is a binary file, not text (%d bytes)." % len(data))
        name = name or "decrypted.bin"
    if name:
        st.download_button("Download the decrypted file", data, name)


def decrypt_page(backend, ch_err):
    st.subheader("Decrypt a stego audio and measure it")
    st.write("A passphrase alone cannot decrypt: it only unlocks the receiver's **secret key file** "
             "(`.dk.enc`) that was made for this message.")
    wav = st.file_uploader("Stego audio (the WAV with the hidden message)", type=["wav"], key="own_wav")
    if wav:
        st.audio(wav.getvalue(), format="audio/wav")
    dk = st.file_uploader("Receiver's secret key file (.dk.enc)", type=["enc"], key="own_dk")
    qk = st.file_uploader("Simulated-QKD key file (only for hybrid-qkdsim)", type=["key"], key="own_qkd")
    pw = st.text_input("Passphrase", type="password", key="own_pw")

    if st.button("Decrypt", type="primary", disabled=not (wav and dk and pw)):
        st.session_state.pop("dec", None)
        if wav.size > MAX_MB * 1024 * 1024:
            st.error("File is larger than %d MB." % MAX_MB)
            return
        stego = wav.getvalue()
        mine = P.HIDES.get(hashlib.sha256(stego).hexdigest(), {})
        record = mine.get("record")
        with tempfile.TemporaryDirectory(prefix="pqc_own_") as tmp:      # uploads are deleted afterwards
            tmp = Path(tmp)
            (tmp / "stego.wav").write_bytes(stego)
            (tmp / "receiver.dk.enc").write_bytes(dk.getvalue())
            if qk:
                (tmp / "qkd.key").write_bytes(qk.getvalue())
            try:
                with st.spinner("Decrypting and measuring..."):
                    res = P.decrypt(tmp / "stego.wav", tmp / "receiver.dk.enc", pw,
                                    tmp / "qkd.key" if qk else None, backend)
                    gcm = res["trace"]["header"]["cipher"] == "AES-GCM"
                    keys = res["_keys_for_analysis"]
                    res["avalanche"] = P.avalanche({"_keys_for_analysis": keys, "message": res["data"],
                                                    "gcm": gcm, "carrier": tmp / "stego.wav"})
                    res["bits"] = None
                    if record:
                        res["bits"] = P.embedded_bit_errors(tmp / "stego.wav", keys,
                                                            bytes.fromhex(record["header_hex"]),
                                                            bytes.fromhex(record["body_hex"]))
            except Exception as exc:
                st.error("Decryption failed: %s" % exc)
                receiver_keys(getattr(exc, "trace", {}))
                return
        res.update(stego=stego, record=record, original=mine.get("cover"), message=mine.get("message"))
        st.session_state.dec = res

    res = st.session_state.get("dec")
    if res and wav and hashlib.sha256(wav.getvalue()).digest() == hashlib.sha256(res["stego"]).digest():
        tab, report, report_slot = show_results(res, ch_err)
        if dk and pw:
            with tab:
                report["robustness"] = robustness_section(res, dk.getvalue(), qk.getvalue() if qk else None, pw,
                                                          backend)
        report["backend"] = P.F.backend_banner(backend)
        report_slot.download_button("📄 Download report (PDF)", lambda: PDF.build(report), "stego_report.pdf",
                                    "application/pdf", type="primary", on_click="ignore")


def robustness_section(res, dk, qkd, passphrase, backend):
    st.subheader("Extra: robustness test (does the message survive an attack?)")
    st.write("Each attack changes a copy of your stego file. The project's extract() is then run on that copy, "
             "and the embedded bits are read back and counted. Nothing is pre-filled.")
    if not R.has_ffmpeg():
        st.warning("ffmpeg is not on PATH, so the resample and MP3 attacks will be listed as not run.")
    names = st.multiselect("Attacks to run", list(R.ATTACKS), default=list(R.ATTACKS))
    key = hashlib.sha256(res["stego"] + dk + passphrase.encode()).hexdigest()
    if st.button("Run robustness test", disabled=not names):
        with st.spinner("Attacking and decrypting..."):
            st.session_state.robust = (key, R.run(names, res["stego"], dk, passphrase, res["data"],
                                                  res["_keys_for_analysis"], res["record"], qkd, backend))
    stored = st.session_state.get("robust")
    if not stored or stored[0] != key:
        return
    rows = stored[1]
    ran = [r for r in rows if r["Message recovered"] != "-"]
    c1, c2 = st.columns(2)
    c1.metric("Attacks survived", "%d of %d run" % (sum(r["Message recovered"] == "yes" for r in ran), len(ran)))
    measured = [r for r in rows if r["BER total"] is not None]
    c2.metric("Attacks with BER = 0", "%d of %d" % (sum(r["BER total"] == 0 for r in measured), len(measured))
              if measured else NA)
    table = [dict(r, **{k: "-" if r[k] is None else "%.5f" % r[k] for k in ("BER total", "BER header", "BER body")},
                  **{"SNR vs stego (dB)": "-" if r["SNR vs stego (dB)"] is None else "%.2f" % r["SNR vs stego (dB)"],
                     "Samples": "-" if r["Samples"] is None else str(r["Samples"])}) for r in rows]
    st.dataframe(table, hide_index=True, width="stretch")
    if measured:
        fig = go.Figure(go.Bar(y=[r["Attack"] for r in measured], x=[r["BER total"] for r in measured],
                               orientation="h", marker_color=BLUE,
                               text=["%.3f" % r["BER total"] for r in measured]))
        fig.update_layout(title="Bit error rate after each attack (0 = intact, about 0.5 = lost)",
                          xaxis_title="BER", xaxis_range=[0, 0.6], yaxis_autorange="reversed",
                          height=80 + 28 * len(measured), margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("BER is available only for a file hidden by this running app.")
    text = io.StringIO()
    wr = csv.DictWriter(text, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
    st.download_button("Download robustness results (CSV)", text.getvalue(), "robustness.csv", "text/csv")
    st.caption("One clip, one noise seed per level: an illustration on your file, not the report's E7 experiment. "
               "A wrong bit anywhere makes authentication fail, so the message is all or nothing.")
    return rows


def show(v, fmt):
    return "infinite" if np.isinf(v) else fmt % v


def metric_grid(rows):
    for row in rows:
        for col, (name, val) in zip(st.columns(4), row):
            col.metric(name, val)


def line(traces, title, ytitle, xtitle="time (s)"):
    f = go.Figure()
    for tx, ty, name, colour in traces:
        f.add_scatter(x=tx, y=ty, name=name, line=dict(color=colour, width=1))
    f.update_layout(title=title, yaxis_title=ytitle, xaxis_title=xtitle, height=320,
                    margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(f, width="stretch")


def load_pair(res):
    """(rate, original samples, stego samples), or None when this app did not make the stego file."""
    if not res["original"]:
        return None
    rate, x = P.read_wav(io.BytesIO(res["original"]))
    _, y = P.read_wav(io.BytesIO(res["stego"]))
    return rate, x, y


def show_results(res, ch_err):
    show_message(res["data"], Path(str((res["record"] or {}).get("file_name") or "")).name or None)
    message, record = res["message"], res["record"]
    if message is not None and res["data"] != message:
        st.error("The decrypted message differs from the original.")
    pair = load_pair(res)
    q = M.all_quality(pair[1], pair[2]) if pair else None
    av = res["avalanche"]
    msg_ber = M.ber(message, res["data"]) if message is not None else None
    qb = P.measure_qber(ch_err, seed=7)
    qb_eve = P.measure_qber(ch_err, eve=True, seed=7)

    def quality(key, fmt):
        return show(q[key], fmt) if q else NA

    imp = M.imperceptibility(pair[1], pair[2]) if pair else None
    bits = res["bits"]
    UI.cards([
        ("Message", "Recovered ✔", "%d bytes, authentication passed" % len(res["data"]), UI.TEAL),
        ("PSNR", show(q["PSNR_dB"], "%.2f dB") if q else NA, "original vs stego audio", UI.BLUE),
        ("Bit error rate", "%.6f" % (bits[0] / bits[1]) if bits else NA,
         "%d wrong of %d embedded bits" % bits if bits else "file not hidden by this app", UI.MAGENTA),
        ("Imperceptibility", imp["verdict"] if imp else NA,
         "%d of %d objective checks" % (imp["passed"], imp["total"]) if imp else "file not hidden by this app",
         UI.ORANGE)])
    st.subheader("Measured parameters")
    metric_grid([
        [("MSE (LSB²)", quality("MSE", "%.4f")), ("RMSE (LSB)", quality("RMSE", "%.4f")),
         ("PSNR (dB)", quality("PSNR_dB", "%.2f")), ("SNR (dB)", quality("SNR_dB", "%.2f"))],
        [("SSIM", quality("SSIM", "%.8f")), ("Correlation (CC)", quality("CC", "%.8f")),
         ("BER, embedded bits", "%.6f" % (bits[0] / bits[1]) if bits else NA),
         ("BER, message", "%.6f" % msg_ber if msg_ber is not None else NA)],
        [("QBER, BB84-sim", "%.2f %%" % (100 * qb["qber_mean"])),
         ("QBER with eavesdropper", "%.2f %%" % (100 * qb_eve["qber_mean"])),
         ("Avalanche effect", "%.1f %%" % av[0]["mean_percent"]),
         ("Segmental SNR (dB)", quality("segmental_SNR_dB", "%.2f"))]])
    if not q:
        st.info("This app did not hide this file (or it was restarted since), so there is no original audio to "
                "compare with. Hide the message on the Hide page and decrypt it while the app is still running.")
    st.caption(("BER counted over %d embedded bits (%d wrong). " % (bits[1], bits[0]) if bits else "")
               + "QBER comes from the project's BB84 simulation (%d sessions, channel error %.1f %%): it describes "
                 "a simulated quantum channel, not this audio file." % (qb["sessions"], 100 * ch_err))

    st.markdown("**Avalanche effect** (one input bit flipped, %d trials each, IV held fixed)" % av[0]["trials"])
    st.dataframe([{"Test": a["test"], "Bits / positions changed (%)": round(a["mean_percent"], 2),
                   "Std dev": round(a["sd"], 2)} for a in av], hide_index=True, width="stretch")
    st.caption("About 50% is ideal for a key or hash output. In CBC a flipped message bit changes only its block and "
               "the blocks after it; in GCM it changes exactly one ciphertext bit (the tag still changes by about "
               "half). For the permutation key the figure is the share of positions that move, so close to 100% is "
               "expected.")

    st.subheader("Imperceptibility")
    if pair:
        box = {"PASS": st.success, "PARTLY": st.warning, "FAIL": st.error}[imp["verdict"]]
        box("%s: %d of %d objective checks passed." % (imp["verdict"], imp["passed"], imp["total"]))
        st.dataframe([{"Check": c["check"], "Measured": "%.6g" % c["value"], "Minimum": c["minimum"],
                       "Result": "pass" if c["pass"] else "fail"} for c in imp["checks"]],
                     hide_index=True, width="stretch")
        st.caption("Objective measures only. No listening test or perceptual model (PESQ, ODG) was run.")
    else:
        st.write("Not available for this file.")
    st.subheader("Computational time of each stage")
    hide_times = record["times_hide"] if record else {}
    fig = go.Figure()
    for side, times, colour in (("Hide", hide_times, BLUE), ("Extract", res["times_extract"], GREEN)):
        if times:
            fig.add_bar(y=["%s: %s" % (side, k) for k in times], x=list(times.values()), orientation="h",
                        name=side, marker_color=colour, text=["%.2f ms" % v for v in times.values()])
    fig.update_layout(height=480 if hide_times else 260, xaxis_title="milliseconds", yaxis_autorange="reversed",
                      margin=dict(l=10, r=10, t=10, b=10), showlegend=True)
    st.plotly_chart(fig, width="stretch")
    st.caption(("Hide %.1f ms (including key generation, measured when the file was made), "
                % sum(hide_times.values()) if hide_times else "Hide times are not available for this file. ")
               + "extract %.1f ms. One run each, so expect variation." % sum(res["times_extract"].values()))
    report_slot = st.empty()          # the download button; filled last, so the PDF has the test results too
    st.subheader("More details")
    t_keys, t_sec = st.tabs(["🔑 Keys", "🛡 Security tests"])
    with t_keys:
        receiver_keys(res["trace"], record["sender_trace"] if record else None)
    with t_sec:
        steg = XU.steganalysis_section(res, pair) if pair else None
        signature = XU.verify_section(res)
    report = {"header": res["trace"]["header"], "message_bytes": len(res["data"]),
              "stego_sha": res["stego_sha_after"], "quality": q, "bits": bits, "ber_message": msg_ber,
              "qber": qb, "qber_eve": qb_eve, "avalanche": av, "imperceptibility": imp,
              "time_hide": record["times_hide"] if record else {}, "time_extract": res["times_extract"],
              "unchanged": res["stego_sha_before"] == res["stego_sha_after"], "steg": steg,
              "signature": signature, "robustness": None}
    return t_sec, report, report_slot


page = st.radio("Page", ["Hide", "Decrypt and measure"], horizontal=True,
                label_visibility="collapsed")
if page == "Hide":              # the receiver reads these three from the audio header, so no settings there
    with st.sidebar:
        st.header("Settings")
        level = st.selectbox("ML-KEM level", [768, 512, 1024])
        modes = ["pqc", "hybrid-x25519", "hybrid-qkdsim"] if level == 768 else ["pqc", "hybrid-qkdsim"]
        mode = st.selectbox("Mode", modes, help="hybrid-qkdsim uses a SIMULATED QKD key. It is not quantum security.")
        gcm = st.radio("Cipher", ["AES-CBC + HMAC", "AES-GCM"]) == "AES-GCM"

if page == "Decrypt and measure":
    decrypt_page(BACKEND, CHANNEL_ERROR)
    st.stop()

st.subheader("1. Input")
up = st.file_uploader("Upload a short WAV (16-bit mono PCM, up to %d MB)" % MAX_MB, type=["wav"])
samples = sorted((ROOT / "audio" / "carriers").glob("*.wav"))
pick = st.selectbox("or use a project clip", [p.name for p in samples], disabled=up is not None)
what = st.radio("Hide", ["Text message", "File"], horizontal=True)
file_name = None
if what == "File":
    secret = st.file_uploader("Small file to hide (it must fit in the clip)", key="secret_file")
    message = secret.getvalue() if secret else b""
    file_name = Path(secret.name).name if secret else None
else:
    message = st.text_area("Secret message", "Hello, this is a secret message.")
passphrase = st.text_input("Passphrase for the receiver's secret key (8+ characters)", type="password")

carrier = None
if up is not None:
    if up.size > MAX_MB * 1024 * 1024:
        st.error("File is larger than %d MB." % MAX_MB)
    else:
        carrier = work / "carrier.wav"
        carrier.write_bytes(up.getvalue())
elif samples:
    carrier = ROOT / "audio" / "carriers" / pick
if carrier:
    try:
        room = P.F.max_payload_bytes(carrier, level, mode, gcm)
        st.info("Room for a message in this clip: %s bytes. Your message: %d bytes."
                % (max(room, 0), len(message.encode() if isinstance(message, str) else message)))
    except P.F.FacadeError as exc:
        st.error(str(exc))
        carrier = None

if st.button("Hide message", type="primary", disabled=carrier is None or not message):
    st.session_state.pop("run", None)
    try:
        with st.spinner("Generating keys, encrypting and embedding..."):
            run = P.run_hide(carrier, message, work, passphrase, level, mode, gcm, BACKEND, CHANNEL_ERROR)
        run["cover_bytes"] = run["carrier"].read_bytes()
        run["file_name"] = file_name
        st.session_state.run = run
        P.remember(run)
    except Exception as exc:          # FacadeError messages carry no secrets
        st.error("Hide failed: %s" % exc)

run = st.session_state.get("run")
if not run:
    st.stop()

st.success("Message hidden. %s" % run["backend_banner"])
if "NOT the liboqs" in run["backend_banner"]:
    st.warning("liboqs is not available here, so these timings are not headline results.")
st.caption("Settings used: ML-KEM-%d, %s, %s. Press Hide again after changing anything."
           % (run["level"], run["mode"], "AES-GCM" if run["gcm"] else "AES-CBC + HMAC"))
UI.cards([("Message hidden", "%d bytes" % len(run["message"]), "encrypted before hiding", UI.TEAL),
          ("Header in audio", "%d bytes" % len(run["header"]), "includes the %d B KEM ciphertext" % run["kem_ct_len"],
           UI.BLUE),
          ("Hide time", "%.0f ms" % sum(run["times_hide"].values()), "including key generation", UI.ORANGE),
          ("Samples", "{:,}".format(P.read_wav(run["carrier"])[1].size), "in the carrier clip", UI.MAGENTA)])
st.audio(run["stego"].read_bytes(), format="audio/wav")
st.write("Save these files (they are temporary). Decryption and all measurements are on the "
         "**Decrypt and measure** page.")
c = st.columns(3)
c[0].download_button("Stego WAV", run["stego"].read_bytes(), "stego.wav", "audio/wav")
c[1].download_button("Secret key (.dk.enc)", run["dk"].read_bytes(), "receiver.dk.enc")
c[2].download_button("Public key (.ek)", run["ek"].read_bytes(), "receiver.ek")
if run["qkd_file"]:
    c[0].download_button("Simulated-QKD key", run["qkd_file"].read_bytes(), "qkd_sim.key")
sender_keys(run["trace"], run["mode"])
XU.sign_section(run)

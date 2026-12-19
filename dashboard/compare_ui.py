"""Page "Compare 3 audios".
1 = original cover audio, 2 = stego audio (a secret AUDIO file is hidden in it),
3 = the audio recovered from the extracted data (the hidden secret audio after decryption).
Every number is computed from the sample arrays; nothing is typed in."""
import hashlib
import io
import wave
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from matplotlib.backends.backend_pdf import PdfPages

import compare as C
import pdf_report as PDF
import pipeline as P
import style as UI

ROOT = P.ROOT
MAX_MB = 10
BLUE, ORANGE, TEAL, MAGENTA = UI.BLUE, UI.ORANGE, UI.TEAL, UI.MAGENTA
NAMES = ("1 original cover", "2 stego", "3 recovered hidden audio")
COLOURS = (BLUE, ORANGE, TEAL)


def _fmt(v):
    if isinstance(v, str):
        return v
    if isinstance(v, (int, np.integer)):
        return "{:,}".format(int(v))
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "not available"
    if np.isinf(v):
        return "infinite" if v > 0 else "-infinite"
    return "%.6g" % v if abs(v) < 0.01 and v != 0 else "%.4f" % v if abs(v) < 10 else "%.2f" % v


def _demo_wav(seconds=2.0, rate=8000):
    """A short 16-bit mono WAV (two tones) to use as the secret audio when you have none."""
    t = np.arange(int(seconds * rate)) / rate
    x = (9000 * np.sin(2 * np.pi * 440 * t) * np.minimum(1, 4 * t) + 5000 * np.sin(2 * np.pi * 660 * t)).astype(np.int16)
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(x.tobytes())
    return b.getvalue()


def _inputs():
    """-> (cover, stego, dk, qkd or None, passphrase, original secret bytes or None) or None while something is missing."""
    last = st.session_state.get("run")
    opts = (["Use my last hide (Hide page)"] if last and last.get("cover_bytes") and Path(last["stego"]).is_file() else []) + ["Upload files"]
    choice = st.radio("Audio files", opts, horizontal=True, key="cmp_src_%d" % len(opts))
    qk = secret = None
    if choice.startswith("Use my last"):
        ob, sb, dk = last["cover_bytes"], Path(last["stego"]).read_bytes(), Path(last["dk"]).read_bytes()
        st.caption("Original, stego and receiver key file come from your last hide. Type the passphrase you used.")
        if last.get("qkd_file"):
            qk = Path(last["qkd_file"]).read_bytes()
        if last.get("message") and C.is_wav(last["message"]):
            secret = last["message"]
        elif last.get("message"):
            st.warning("The data you hid last time is not a WAV audio file, so there is no hidden audio to compare. "
                       "Hide a WAV file on the Hide page (File option).")
    else:
        c1, c2 = st.columns(2)
        a = c1.file_uploader("1. Original cover WAV (without the hidden data)", type=["wav"], key="cmp_a")
        b = c2.file_uploader("2. Stego WAV (the secret audio is hidden in it)", type=["wav"], key="cmp_b")
        d = c1.file_uploader("Receiver's secret key file (.dk.enc)", type=["enc"], key="cmp_dk")
        q = c2.file_uploader("Simulated-QKD key file (only for hybrid-qkdsim)", type=["key"], key="cmp_qkd")
        o = c1.file_uploader("Original secret audio (optional, to prove the recovered audio is identical)", type=["wav"], key="cmp_sec")
        secret = o.getvalue() if o else None
        for f in (a, b):
            if f is not None and f.size > MAX_MB * 1024 * 1024:
                st.error("%s is larger than %d MB." % (f.name, MAX_MB))
                return None
        if not (a and b and d):
            st.info("Give the original WAV, the stego WAV and the receiver's key file.")
            return None
        ob, sb, dk, qk = a.getvalue(), b.getvalue(), d.getvalue(), (q.getvalue() if q else None)
    pw = st.text_input("Passphrase of the receiver's secret key", type="password", key="cmp_pw")
    return (ob, sb, dk, qk, pw, secret) if pw else None


def _extract(sb, dk, qk, pw):
    """Run the project's extract() on the stego file."""
    with tempfile.TemporaryDirectory(prefix="pqc_cmp_") as tmp:
        tmp = Path(tmp)
        (tmp / "stego.wav").write_bytes(sb)
        (tmp / "receiver.dk.enc").write_bytes(dk)
        if qk:
            (tmp / "qkd.key").write_bytes(qk)
        return P.decrypt(tmp / "stego.wav", tmp / "receiver.dk.enc", pw, tmp / "qkd.key" if qk else None, "auto")


def _plots(x, y, z, rx, rz):
    """x cover, y stego (same rate rx), z recovered hidden audio (rate rz)."""
    t = np.arange(len(x)) / rx
    dur = len(x) / rx
    st.markdown("**1. Cover against stego: waveform (zoom into a part)**")
    win = st.slider("Window length (ms)", 5, int(max(10, min(2000, dur * 1000))), int(min(50, max(10, dur * 1000))), key="cmp_win")
    start = st.slider("Window start (s)", 0.0, max(0.0, dur - win / 1000), 0.0, step=0.01, key="cmp_start")
    i0, i1 = int(start * rx), int(start * rx + win / 1000 * rx)
    f = go.Figure()
    for c, n, col in ((x, NAMES[0], BLUE), (y, NAMES[1], ORANGE)):
        f.add_scatter(x=t[i0:i1], y=c[i0:i1], name=n, line=dict(color=col, width=1))
    f.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="time (s)", yaxis_title="sample value")
    st.plotly_chart(f, width="stretch")

    st.markdown("**2. Cover against stego: change per block (largest change)**")
    d = np.abs(y.astype(np.int32) - x.astype(np.int32))
    block = max(1, len(d) // 1500)
    m = len(d) // block
    f = go.Figure(go.Scatter(x=t[:m * block:block], y=np.max(d[:m * block].reshape(m, block), axis=1), line=dict(color=MAGENTA, width=1)))
    f.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="time (s)", yaxis_title="change (int16 steps)")
    st.plotly_chart(f, width="stretch")
    vals, counts = C.difference_histogram(x, y)
    keep = np.abs(vals) <= 20
    f = go.Figure(go.Bar(x=vals[keep], y=counts[keep], marker_color=MAGENTA))
    f.update_layout(height=220, margin=dict(l=10, r=10, t=30, b=10), title="How many samples changed by each amount (-20 to 20)",
                    xaxis_title="change (int16 steps)", yaxis_title="samples", yaxis_type="log")
    st.plotly_chart(f, width="stretch")

    st.markdown("**3. SNR over time, cover against stego (1024-sample frames)**")
    s = C.frame_snr(x, y)
    f = go.Figure(go.Scatter(x=np.arange(len(s)) * 1024 / rx, y=s, line=dict(color=MAGENTA, width=1)))
    f.add_hline(y=20, line_dash="dot", annotation_text="20 dB guideline")
    f.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="time (s)", yaxis_title="SNR (dB)")
    st.plotly_chart(f, width="stretch")

    st.markdown("**4. Spectrum of all three audios (loudness at each frequency)**")
    f = go.Figure()
    for c, r, n, col in ((x, rx, NAMES[0], BLUE), (y, rx, NAMES[1], ORANGE), (z, rz, NAMES[2], TEAL)):
        if c is None:
            continue
        seg = min(len(c), 1 << 15)
        sp = 20 * np.log10(np.abs(np.fft.rfft(c[:seg].astype(np.float64) * np.hanning(seg))) + 1e-9)
        f.add_scatter(x=np.fft.rfftfreq(seg, 1 / r), y=sp, name=n, line=dict(color=col, width=1))
    f.update_layout(height=290, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="frequency (Hz)", yaxis_title="level (dB)")
    st.plotly_chart(f, width="stretch")

    if z is not None:
        st.markdown("**5. The recovered hidden audio (waveform)**")
        tz = np.arange(len(z)) / rz
        k = max(1, len(z) // 4000)
        f = go.Figure(go.Scatter(x=tz[::k], y=z[::k], line=dict(color=TEAL, width=1)))
        f.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="time (s)", yaxis_title="sample value")
        st.plotly_chart(f, width="stretch")


def build_pdf(facts, rows_a, rows_b, props, x, y, rate):
    """PDF of this comparison: only values passed in are printed. The audio itself is not embedded."""
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        doc = PDF._Doc(pdf)
        doc.banner("Cover, stego and recovered hidden audio", datetime.now().strftime("%Y-%m-%d %H:%M"))
        doc.heading("Extraction")
        doc.table(["Item", "Value"], [[k, v] for k, v in facts], [1.5, 3])
        doc.heading("A. Original cover against stego (computed)")
        doc.table(["Parameter", "Unit", "Value", "Threshold", "Result"],
                  [(n, u, _fmt(v), t or "", ok) for g, n, v, u, m, t, ok in rows_a], [2.0, 0.8, 1.2, 0.9, 0.7], size=7.5)
        if rows_b:
            doc.heading("B. Original secret audio against recovered audio (computed)")
            doc.table(["Parameter", "Unit", "Value"], [(n, u, _fmt(v)) for g, n, v, u, m, t, ok in rows_b], [2.2, 0.8, 1.4], size=7.5)
        if props:
            doc.heading("C. Properties of the audios")
            names = [p[0] for p in props]
            doc.table(["Property"] + names, [[props[0][1][i][0]] + [_fmt(p[1][i][1]) + " " + props[0][1][i][2] for p in props]
                                             for i in range(len(props[0][1]))], [1.6] + [1.4] * len(names), size=7.5)
        t = np.arange(len(x)) / rate
        i1 = min(len(x), int(rate * 0.05))

        def wave(ax):
            ax.plot(t[:i1], x[:i1], color=PDF.BLUE, lw=0.8, label=NAMES[0])
            ax.plot(t[:i1], y[:i1], color=PDF.ORANGE, lw=0.8, label=NAMES[1])
            ax.set_xlabel("time (s)", fontsize=7)
            ax.legend(fontsize=7)
        doc.heading("First 50 ms: cover and stego")
        doc.chart(0.2, wave)
        doc.note("Objective measures only: no listening test, no PESQ. Cover and recovered audio have different content, so distortion "
                 "measures between them are not meaningful and are not reported. Message, passphrase and keys are not in this report.")
        doc.close()
    return buf.getvalue()


def _csv(sections):
    import csv
    out = io.StringIO()
    w = csv.writer(out)
    for title, rows in sections:
        w.writerow([title])
        for r in rows:
            w.writerow([_fmt(c) if not isinstance(c, str) else c for c in r])
        w.writerow([])
    return out.getvalue().encode("utf-8")


def page():
    st.markdown("### Compare three audios")
    st.caption("1 = original cover audio. 2 = stego audio (a secret AUDIO file is hidden inside it). 3 = the audio that comes out when the "
               "hidden data is extracted and decrypted. Every parameter is calculated from the samples; nothing is typed in.")
    with st.expander("I have no secret audio to hide"):
        st.write("Download this short demo WAV, then on the Hide page choose File and hide it in your cover audio.")
        st.download_button("Demo secret audio (2 s, 8 kHz)", _demo_wav(), "secret_demo.wav", "audio/wav")
    got = _inputs()
    if not got:
        return
    ob, sb, dk, qk, pw, secret = got
    key = hashlib.sha256(ob + sb + dk + (qk or b"") + pw.encode() + (secret or b"")).hexdigest()
    if st.button("Decrypt and compare", type="primary"):
        st.session_state.pop("cmp", None)
        try:
            with st.spinner("Extracting the hidden data and measuring..."):
                res = _extract(sb, dk, qk, pw)
            st.session_state.cmp = {"key": key, "res": res}
        except Exception as exc:
            st.error("Decryption failed: %s" % exc)
            return
    cmp = st.session_state.get("cmp")
    if not cmp or cmp["key"] != key:
        return
    res = cmp["res"]
    rec = res["data"]
    try:
        rx, x = C.read_wav_bytes(ob, "the original cover")
        ry, y = C.read_wav_bytes(sb, "the stego file")
        x, y, note = C.align(rx, x, ry, y)
    except C.CompareError as exc:
        st.error(str(exc))
        return
    if note:
        st.warning(note)

    rec_is_wav = C.is_wav(rec)
    z = rz = None
    if rec_is_wav:
        try:
            rz, z = C.read_wav_bytes(rec, "the recovered hidden audio")
        except C.CompareError as exc:
            st.warning("The recovered data is a WAV, but its numbers cannot be measured here: %s. Bytes are still compared." % exc)
    exact = None if secret is None else (hashlib.sha256(secret).digest() == hashlib.sha256(rec).digest())
    UI.cards([("Recovered", "%d bytes" % len(rec), "hidden data taken out of audio 2", TEAL),
              ("Recovered data is a WAV", "yes" if rec_is_wav else "no", "RIFF/WAVE header check", BLUE if rec_is_wav else MAGENTA),
              ("Same as original secret", "not known" if exact is None else ("yes" if exact else "NO"),
               "SHA-256 of recovered vs original secret", ORANGE if exact is None else (TEAL if exact else MAGENTA)),
              ("Extraction time", "%.0f ms" % res["total_ms"], "open key, decapsulate, decrypt", BLUE)])
    if not rec_is_wav:
        st.warning("The recovered data is not an audio file, so audio 3 does not exist for this stego file. Only cover against stego is compared. "
                   "Hide a WAV file (Hide page, File option) to get all three audios.")
        try:
            st.text_area("Recovered message", rec.decode("utf-8"), disabled=True)
        except UnicodeDecodeError:
            st.download_button("Recovered file", rec, "recovered.bin")
    st.info("Extraction only READS the stego audio; it does not remove the data or change a sample. Audio 3 is therefore the hidden "
            "audio itself, rebuilt from the bytes that were decrypted, not the stego file again.")

    a, b, c = st.columns(3)
    a.write(NAMES[0]); a.audio(ob, format="audio/wav")
    b.write(NAMES[1]); b.audio(sb, format="audio/wav")
    if rec_is_wav:
        c.write(NAMES[2]); c.audio(rec, format="audio/wav")
    if secret is not None:
        st.write("Original secret audio (before hiding)")
        st.audio(secret, format="audio/wav")

    rows_a = C.parameters(x, y, rx)
    g = {r[1]: r for r in rows_a}
    UI.cards([("SNR (1 vs 2)", _fmt(g["SNR"][2]) + " dB", "cover against the change", TEAL),
              ("PSNR (1 vs 2)", _fmt(g["PSNR"][2]) + " dB", "peak SNR", BLUE),
              ("SSIM (1 vs 2)", _fmt(g["SSIM"][2]), "1.0 = identical", ORANGE),
              ("Changed (1 vs 2)", _fmt(g["Changed samples (percent)"][2]) + " %", "of all samples", MAGENTA)])
    v = C.verdict(x, y)
    (st.success if v["verdict"] == "PASS" else st.warning)(
        "Objective imperceptibility checks, cover vs stego: %s (%d of %d passed). A measurement, not a listening test."
        % (v["verdict"], v["passed"], v["total"]))

    st.subheader("A. Original cover (1) against stego (2)")
    st.caption("Same content apart from the hidden data, so distortion measures are meaningful.")
    st.table({"Group": [r[0] for r in rows_a], "Parameter": [r[1] for r in rows_a], "Value": [_fmt(r[2]) for r in rows_a],
              "Unit": [r[3] for r in rows_a], "Threshold": [r[5] or "" for r in rows_a], "Result": [r[6] for r in rows_a],
              "Meaning": [r[4] for r in rows_a]})

    rows_b = []
    if exact is not None and z is not None and rec_is_wav:
        try:
            r0, s0 = C.read_wav_bytes(secret, "the original secret audio")
            s0, zz, _ = C.align(r0, s0, rz, z)
            rows_b = C.parameters(s0, zz, rz)
        except C.CompareError as exc:
            st.warning("Original secret against recovered audio could not be measured: %s" % exc)
    if exact is not None:
        st.subheader("B. Original secret audio against recovered audio (3)")
        (st.success if exact else st.error)("Recovered bytes are %s the original secret audio (SHA-256 %s)."
                                             % ("IDENTICAL to" if exact else "DIFFERENT from", hashlib.sha256(rec).hexdigest()[:16] + "..."))
        if rows_b:
            st.table({"Parameter": [r[1] for r in rows_b], "Value": [_fmt(r[2]) for r in rows_b], "Unit": [r[3] for r in rows_b]})
    else:
        st.caption("B (original secret against recovered) needs the original secret audio: use your last hide, or upload it above.")

    props = [(NAMES[0], C.properties(x, rx, len(ob))), (NAMES[1], C.properties(y, rx, len(sb)))]
    if z is not None:
        props.append((NAMES[2], C.properties(z, rz, len(rec))))
    st.subheader("C. All three audios side by side")
    st.caption("Each column is measured from that file alone. Cover and recovered audio carry different content, so SNR or PSNR between them "
               "would mean nothing and is not shown.")
    st.table({"Property": ["%s (%s)" % (n, u) for n, _, u in props[0][1]], **{n: [_fmt(val) for _, val, _ in p] for n, p in props}})

    facts = [("Recovered bytes", str(len(rec))), ("Recovered data is a WAV", "yes" if rec_is_wav else "no"),
             ("Same as original secret", "not known" if exact is None else ("yes" if exact else "no")),
             ("Extraction time (ms)", "%.0f" % res["total_ms"]), ("SHA-256 recovered", hashlib.sha256(rec).hexdigest()[:32] + "..."),
             ("Stego unchanged by extraction", "yes" if res["stego_sha_before"] == res["stego_sha_after"] else "no")]
    sections = [("A. cover vs stego", [("group", "parameter", "value", "unit", "threshold", "result")] +
                 [(r[0], r[1], r[2], r[3], r[5] or "", r[6]) for r in rows_a]),
                ("C. properties", [("property", "unit") + tuple(n for n, _ in props)] +
                 [(n, u) + tuple(p[1][i][1] for _, p in [(0, q) for q in props]) for i, (n, _, u) in enumerate(props[0][1])])]
    if rows_b:
        sections.insert(1, ("B. secret vs recovered", [("group", "parameter", "value", "unit", "threshold", "result")] +
                            [(r[0], r[1], r[2], r[3], r[5] or "", r[6]) for r in rows_b]))
    d1, d2 = st.columns(2)
    d1.download_button("Parameters (CSV)", _csv(sections), "three_audio_comparison.csv", "text/csv")
    d2.download_button("Report (PDF)", build_pdf(facts, rows_a, rows_b, props, x, y, rx), "three_audio_comparison.pdf", "application/pdf")
    st.subheader("Charts")
    _plots(x, y, z, rx, rz)

"""Screens for the extra features. All numbers come from extras.py, computed on demand."""
import hashlib

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import extras as X
import pipeline as P

BLUE, ORANGE = "#2563eb", "#ea580c"


def _sender_keys_of_session():
    if "sender_sig" not in st.session_state:
        st.session_state.sender_sig = X.S.generate_signing_keys()
    return st.session_state.sender_sig


def sign_section(run):
    st.subheader("Extra: sign the file (ML-DSA-65)")
    if not X.S.available():
        st.info("Needs liboqs with ML-DSA-65, which is not available here.")
        return
    stego = run["stego"].read_bytes()
    entry = P.HIDES[run["stego_sha"]]
    if "signature" not in entry:
        vk, sk = _sender_keys_of_session()
        entry["signature"], entry["sign_ms"] = X.sign_stego(sk, stego)
        entry["vk"] = vk
        entry["ek_check"] = X.receiver_key_check(run["ek"].read_bytes()[7:], run["level"])
    st.write("The sender signed this stego file in %.2f ms. Signature %d bytes, verification key %d bytes, "
             "key fingerprint `%s`. The receiver must get that fingerprint over a trusted channel."
             % (entry["sign_ms"], len(entry["signature"]), len(entry["vk"]), X.S.fingerprint(entry["vk"])))
    c1, c2 = st.columns(2)
    c1.download_button("Signature (.sig)", entry["signature"], "stego.sig")
    c2.download_button("Sender verification key (.vk)", entry["vk"], "sender.vk")
    k = entry["ek_check"]
    st.write("Receiver's public key check (project's `signing.py`): genuine key **%s**, key with one bit changed "
             "**%s**." % ("accepted" if k["genuine"] else "REJECTED", "ACCEPTED" if k["swapped"] else "rejected"))


def verify_section(res):
    st.subheader("Extra: who sent it? (ML-DSA-65 signature)")
    if not X.S.available():
        st.info("Needs liboqs with ML-DSA-65, which is not available here.")
        return
    c1, c2 = st.columns(2)
    sig_up = c1.file_uploader("Signature (.sig)", type=["sig"], key="v_sig")
    vk_up = c2.file_uploader("Sender verification key (.vk)", type=["vk"], key="v_vk")
    mine = P.HIDES.get(hashlib.sha256(res["stego"]).hexdigest(), {})
    signature = sig_up.getvalue() if sig_up else mine.get("signature")
    vk = vk_up.getvalue() if vk_up else mine.get("vk")
    if not (signature and vk):
        st.info("No signature given, so the sender is not verified. Decryption alone does not prove who sent it.")
        return
    ok, tampered_ok, ms = X.verify_stego(vk, res["stego"], signature)
    if ok:
        st.success("Signature valid for this exact file (checked in %.2f ms). Key fingerprint `%s`: compare it "
                   "with the sender's." % (ms, X.S.fingerprint(vk)))
    else:
        st.error("Signature NOT valid for this file: do not trust who it came from.")
    st.write("Same check on a copy with one bit flipped: **%s**." % ("ACCEPTED" if tampered_ok else "rejected"))
    return ok, tampered_ok, ms


def steganalysis_section(res, pair):
    st.subheader("Extra: steganalysis (can statistics see the hiding?)")
    _, x, y = pair
    rows, (h0, h1) = X.steganalysis(x, y, res["trace"]["header"]["header_bytes"])
    st.dataframe([dict(r, **{"Chi-square": "%.2f" % r["Chi-square"], "p-value": "%.3g" % r["p-value"],
                             "Cramer's V": "%.4f" % r["Cramer's V"]}) for r in rows],
                 hide_index=True, width="stretch")
    edges = np.linspace(0, 0.5, len(h0) + 1)
    mid = (edges[:-1] + edges[1:]) / 2
    fig = go.Figure([go.Bar(x=mid, y=h0, name="original", marker_color=BLUE),
                     go.Bar(x=mid, y=h1, name="stego", marker_color=ORANGE)])
    fig.update_layout(title="How far mid-band DCT values sit from the step grid", barmode="group", height=320,
                      xaxis_title="|v - round(v)|", yaxis_title="share of coefficients",
                      margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig, width="stretch")
    seen = [r for r in rows if r["p-value"] < 0.05]
    if seen:
        st.warning("Statistically different (p < 0.05): " + "; ".join(
            "%s, %s (V = %.3f)" % (r["Region"].lower(), r["Statistic"], r["Cramer's V"]) for r in seen)
            + ". So the hiding can be detected by this test. Cramer's V shows how large the difference is.")
    else:
        st.success("None of these tests separates the two files at p < 0.05.")
    st.caption("Uses the original file, which a real attacker normally lacks. Passing these tests would not prove "
               "the hiding is undetectable: stronger detectors exist.")
    return rows

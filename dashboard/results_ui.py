"""Page "Results": the measured numbers from results/v2 and results/v2_tool, with where each one comes from.
Only reads files. Reference-layer numbers (Yatharth's design study) are never mixed into the tool-layer tables.
"""
import csv
import json

import plotly.graph_objects as go
import streamlit as st

import pipeline as P
import style as UI

ROOT = P.ROOT
V2, TOOL = ROOT / "results" / "v2", ROOT / "results" / "v2_tool"
CLAIMS = ROOT / "report" / "claims" / "claims_register_v2.csv"


def rd_csv(path):
    path = path if hasattr(path, "exists") else ROOT / path
    if not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rd_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def need(rows, name):
    if not rows:
        st.info("File not found: %s" % name)
        return False
    return True


def bar(x, ys, title, unit):
    fig = go.Figure()
    for (name, vals), col in zip(ys, (UI.BLUE, UI.TEAL, UI.MAGENTA, UI.ORANGE)):
        fig.add_bar(x=x, y=vals, name=name, marker_color=col)
    fig.update_layout(barmode="group", title=title, yaxis_title=unit, height=340, margin=dict(t=50, b=30),
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch")


def tab_kex(d):
    st.markdown("**E1 key exchange** (Vaibhav, 8 Dec, 100 trials). Only the liboqs rows are headline numbers.")
    rows = d["kex"]
    show = [{"Scheme": r["scheme"], "Back-end": r["backend"], "Headline": "yes" if r["backend"] == "liboqs" else "no",
             "Public key B": r["pk_bytes"], "Cipher-text B": r["ct_bytes"], "Keygen ms": round(r["keygen_ms"], 3),
             "Encaps ms": round(r["encaps_ms"], 3), "Decaps ms": round(r["decaps_ms"], 3),
             "Total ms": round(r["total_ms"], 3)} for r in rows]
    st.dataframe(show, hide_index=True, width="stretch")
    lq = [r for r in rows if r["backend"] == "liboqs"]
    bar([r["scheme"] for r in lq], [("keygen", [r["keygen_ms"] for r in lq]), ("encaps", [r["encaps_ms"] for r in lq]),
                                    ("decaps", [r["decaps_ms"] for r in lq])], "liboqs back-end: time per operation", "ms")
    q = d["qber"]
    fig = go.Figure(go.Scatter(x=[r["qber_pct"] for r in q], y=[r["success_rate"] * 100 for r in q], mode="lines+markers",
                               line=dict(color=UI.MAGENTA)))
    fig.update_layout(title="E4 BB84 simulation: success rate against QBER (simulation, not quantum security)",
                      xaxis_title="QBER %", yaxis_title="success %", height=320, margin=dict(t=50, b=30))
    st.plotly_chart(fig, width="stretch")


def tab_pipeline(d):
    st.warning("E2 was run on 22 Dec on the DELL laptop, but the pipeline it times is still the **older container format** "
               "(AES-CBC + HMAC) on a synthetic 20 s carrier. It is not an end-to-end timing of the newest container.")
    rows = d["pipeline"]
    st.dataframe([{"Scheme": r["scheme"], "Payload B": r["payload_bytes"], "Total ms": round(r["t_total_ms"], 1),
                   "Embed ms": round(r["t_embed_ms"], 1), "Extract ms": round(r["t_extract_ms"], 1),
                   "SNR dB": round(r["snr_db"], 1), "PSNR dB": round(r["psnr_db"], 1), "BER": r["ber"],
                   "Round trip ok": r["ok"]} for r in rows], hide_index=True, width="stretch")
    schemes = sorted({r["scheme"] for r in rows})
    fig = go.Figure()
    for s, col in zip(schemes, (UI.BLUE, UI.TEAL, UI.MAGENTA, UI.ORANGE)):
        pts = [r for r in rows if r["scheme"] == s]
        fig.add_scatter(x=[r["payload_bytes"] for r in pts], y=[r["t_total_ms"] for r in pts], name=s, mode="lines+markers",
                        line=dict(color=col))
    fig.update_layout(title="Total time against payload size", xaxis_type="log", xaxis_title="payload B",
                      yaxis_title="ms", height=340, margin=dict(t=50, b=30), legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, width="stretch")


def tab_container():
    st.info("E8 times the newest container's pack and unpack only (AES-256-GCM). The signature field is a 3,309 B stand-in, so **signing "
            "time is not included**. Overhead bytes are exact; the 2.25 % / 8.66 % figures are of the 20 s clip's capacity.")
    rows = rd_csv(V2 / "e8_median.csv")
    if not need(rows, "results/v2/e8_median.csv"):
        return
    st.dataframe(rows, hide_index=True, width="stretch")
    sig = [r for r in rows if r["payload_B"] == rows[0]["payload_B"]]
    if sig:
        bar([r["cipher"] for r in sig], [("overhead B", [float(r["overhead_B"]) for r in sig])],
            "Container overhead for a %s B payload" % rows[0]["payload_B"], "bytes")


def table_csv(path, note=None, cols=None):
    rows = rd_csv(path)
    if not need(rows, str(path.relative_to(ROOT))):
        return None
    if note:
        st.caption(note)
    st.dataframe([{k: v for k, v in r.items() if not cols or k in cols} for r in rows], hide_index=True, width="stretch")
    return rows


def tab_tool():
    st.success("These are the numbers of the layer that ships: code/audio_layer/audio_v2.py (50 % embed limit), run through "
               "tools/layer_tool.py. Header bytes are stand-ins and ECC is off, as noted in each file.")
    st.markdown("**E5 imperceptibility** (SNR / PSNR) by embed fraction")
    frac = st.select_slider("Embed fraction", ["0.1", "0.3", "0.6", "0.9"], value="0.3")
    rows = rd_csv(TOOL / ("e5_summary_f%s.csv" % frac))
    if need(rows, "e5_summary_f%s.csv" % frac):
        st.dataframe(rows, hide_index=True, width="stretch")
        bar([r["clip"] for r in rows], [("SNR dB", [float(r["snr_mean"]) for r in rows]),
                                        ("PSNR dB", [float(r["psnr_mean"]) for r in rows])], "Fraction %s" % frac, "dB")
    st.markdown("**E7 robustness** (what survives)")
    e7 = rd_csv(TOOL / "e7_results.csv")
    if need(e7, "e7_results.csv"):
        st.dataframe([{k: v for k, v in r.items() if k not in ("layer", "source")} for r in e7], hide_index=True, width="stretch")
        st.caption("Plain embedding without ECC does not survive noise or MP3. Do not claim robustness.")
    st.markdown("**E9 steganalysis** (chi-square on the DCT lattice)")
    e9 = rd_csv(TOOL / "e9_tool_results.csv")
    if need(e9, "e9_tool_results.csv"):
        st.dataframe([{k: v for k, v in r.items() if k in ("clip", "kind", "fraction", "chi2", "p_value", "detected")}
                      for r in e9], hide_index=True, width="stretch")
        st.caption("The test flags stego files: this is not a stealth claim.")
    st.markdown("**E11 header position test**")
    e11 = rd_json(TOOL / "e11_tool_results.json")
    if e11:
        UI.cards([("Files", str(e11["files"]), "tested", UI.BLUE),
                  ("Blind attacker", "%d / %d" % (e11["blind_fixed_region"], e11["files"]), "found the header",
                   UI.TEAL),
                  ("Knows public key", "%d / %d" % (e11["informed_ek"], e11["files"]), "found the header", UI.ORANGE),
                  ("Old v1 control", "%d / %d" % (e11["control_v1_flagged"], e11["files"]), "flagged", UI.MAGENTA)])
        st.write("Pass: **%s**" % e11["E11_TOOL_PASS"])
        for lim in e11.get("limits", []):
            st.markdown("- " + lim)


def tab_reference():
    st.warning("Reference layer = Yatharth's design study (audio_v2_ref.py, 30 % policy, 44.1 kHz only). It is **not shipped** "
               "and these numbers must not be reported as tool numbers.")
    for title, f in (("E5 imperceptibility", "e5_summary.csv"), ("E7 robustness", "e7_results.csv"),
                     ("E9 steganalysis", "e9_results.csv")):
        with st.expander(title):
            table_csv(V2 / f)
    e11 = rd_json(V2 / "e11_results.json")
    if e11:
        with st.expander("E11 header position"):
            st.json(e11)


def tab_claims(d):
    st.markdown("**Where each sheet comes from**")
    st.dataframe([{"Sheet": r["sheet"], "Run date": r["run_date"], "v2 run": "yes" if r["v2_run"] else "PRE-V2",
                   "Source": r["source"]} for r in d["run_info"]], hide_index=True, width="stretch")
    for w in d["warnings"]:
        st.caption("Note: " + w)
    rows = rd_csv(CLAIMS)
    if need(rows, "report/claims/claims_register_v2.csv"):
        flags = {}
        for r in rows:
            flags[r["flag"]] = flags.get(r["flag"], 0) + 1
        st.markdown("**Claims register v2:** %d claims" % len(rows))
        st.dataframe([{"Flag": k, "Count": v} for k, v in sorted(flags.items(), key=lambda kv: -kv[1])],
                     hide_index=True, width="stretch")
        with st.expander("All claims"):
            st.dataframe(rows, hide_index=True, width="stretch")


def page():
    st.markdown("### Results: every measured number and where it came from")
    d = rd_json(V2 / "final_results_v2.json")
    if not d:
        st.error("results/v2/final_results_v2.json not found. Run the workbook build first.")
        return
    t = st.tabs(["Key exchange", "Pipeline (E2)", "Container (E8)", "Tool audio layer", "Reference layer",
                 "Sources and claims"])
    with t[0]:
        tab_kex(d)
    with t[1]:
        tab_pipeline(d)
    with t[2]:
        tab_container()
    with t[3]:
        tab_tool()
    with t[4]:
        tab_reference()
    with t[5]:
        tab_claims(d)

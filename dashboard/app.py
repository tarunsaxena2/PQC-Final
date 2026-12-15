"""Results dashboard (read-only). Reads results/final_results.json. No secrets, no internet needed.

    streamlit run dashboard/app.py
or  python code\\pqc_stego_benchmark.py --dashboard   (after applying patches\\0001-add-dashboard-flag.patch)
"""
import json
import os
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

BLUE, GREEN, ORANGE, PINK = "#1f5fa8", "#2e8b57", "#e08a1e", "#d6457f"
ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("PQC_RESULTS", ROOT / "results" / "final_results.json"))
LABELS = (("QKD", "QKD-sim", GREEN), ("PQC (ML-KEM-768", "PQC-768", BLUE),
          ("PQC (ML-KEM-1024", "PQC-1024", ORANGE), ("Hybrid", "Hybrid", PINK))

st.set_page_config(page_title="PQC audio steganography: results", layout="wide")
st.markdown("<style>div[data-testid='stMetric']{background:#f3f5f8;border-radius:14px;padding:14px 18px}"
            "section.main>div{padding-top:1.2rem}</style>", unsafe_allow_html=True)

if not DATA.exists():
    st.error(f"{DATA} not found. Run the benchmark and merge the results first.")
    st.stop()
D = json.loads(DATA.read_text(encoding="utf-8"))
M = D["meta"]


def label(s):
    for key, name, colour in LABELS:
        if s.startswith(key):
            return name, colour
    return s, "#777777"


pipe = [dict(r, name=label(r["scheme"])[0], colour=label(r["scheme"])[1]) for r in D["pipeline"]]
names = [n for _, n, _ in LABELS if any(r["name"] == n for r in pipe)]
payloads = sorted({r["payload_bytes"] for r in pipe})

st.title("PQC (ML-KEM) hybrid audio steganography")
st.caption(f"Back-end: {M.get('liboqs', 'liboqs')} {M.get('liboqs_version', '')} (liboqs-python {M.get('liboqs_python', '')}) | "
           f"Python {M['python']} | cryptography {M['cryptography']} | numpy {M['numpy']} | scipy {M['scipy']} | psutil {M['psutil']} | "
           f"{M['cpu']} | {M['platform']} | run {M['date']} | power plan {M.get('power_plan', '?')}")

with st.sidebar:
    st.header("Choose")
    scheme = st.selectbox("Scheme", names, index=min(1, len(names) - 1))
    level = st.selectbox("ML-KEM level (E1 chart)", ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"], index=1)
    payload = st.selectbox("Payload", payloads, index=0, format_func=lambda b: f"{b // 1024} KiB")
    st.caption("Read-only. Numbers come from final_results.json. A simulation is not quantum security.")

row = next(r for r in pipe if r["name"] == scheme and r["payload_bytes"] == payload)
qkd = next((r for r in pipe if r["name"] == "QKD-sim" and r["payload_bytes"] == payload), None)
pq = next((r for r in pipe if r["name"] == "PQC-768" and r["payload_bytes"] == payload), None)
k = st.columns(5)
k[0].metric("Key exchange (E2)", f"{row['t_kx_ms']:.3f} ms")
k[1].metric("Wire bytes", f"{row['wire_bytes']:,.0f} B")
k[2].metric("Memory delta", f"{row['proc_delta_mib']:.2f} MiB")
k[3].metric("Latency share rho", f"{row['rho'] * 100:.2f} %")
k[4].metric("PQC-768 vs QKD-sim bytes", f"{pq['wire_bytes'] / qkd['wire_bytes']:.1f}x" if pq and qkd else "n/a")


def style(fig, title, ytitle):
    fig.update_layout(title=title, yaxis_title=ytitle, template="plotly_white", height=360,
                      margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.2))
    return fig


c1, c2 = st.columns(2)
kex = [r for r in D["kex"] if r["scheme"] == level and r["backend"] == "liboqs"]
if kex:
    r = kex[0]
    f = go.Figure(go.Bar(x=["keygen", "encaps", "decaps"], y=[r["keygen_ms"], r["encaps_ms"], r["decaps_ms"]],
                         marker_color=[BLUE, GREEN, ORANGE]))
    c1.plotly_chart(style(f, f"E1: {level} (liboqs), time per stage", "ms"), width="stretch")
f = go.Figure()
for part, colour in (("t_kx_ms", BLUE), ("t_kdf_ms", GREEN), ("t_aes_ms", ORANGE), ("t_embed_ms", PINK), ("t_extract_ms", "#8a8f98")):
    rows = [r for r in pipe if r["name"] == scheme]
    f.add_bar(name=part[2:-3], x=[f"{r['payload_bytes'] // 1024} KiB" for r in rows], y=[r[part] for r in rows], marker_color=colour)
f.update_layout(barmode="stack")
c2.plotly_chart(style(f, f"E2: {scheme}, time per stage", "ms"), width="stretch")

c3, c4 = st.columns(2)
sizes = {}
for r in pipe:
    sizes.setdefault(r["name"], (r["wire_bytes"], r["colour"]))
f = go.Figure(go.Bar(x=list(sizes), y=[v[0] for v in sizes.values()], marker_color=[v[1] for v in sizes.values()]))
c3.plotly_chart(style(f, "E2: wire bytes per scheme", "bytes"), width="stretch")
f = go.Figure()
for n in names:
    rows = [r for r in pipe if r["name"] == n]
    f.add_scatter(name=n, x=[r["payload_bytes"] // 1024 for r in rows], y=[r["proc_delta_mib"] for r in rows],
                  mode="lines+markers", line_color=rows[0]["colour"])
c4.plotly_chart(style(f, "E2: memory delta (process level)", "MiB"), width="stretch")

c5, c6 = st.columns(2)
f = go.Figure()
for n in names:
    rows = [r for r in pipe if r["name"] == n]
    f.add_scatter(name=n, x=[r["payload_bytes"] // 1024 for r in rows], y=[r["psnr_db"] for r in rows],
                  mode="lines+markers", line_color=rows[0]["colour"])
c5.plotly_chart(style(f, "E2: PSNR against payload (KiB)", "dB"), width="stretch")
f = go.Figure(go.Bar(x=[f"{n} {r['payload_bytes'] // 1024} KiB" for n in names for r in pipe if r["name"] == n],
                     y=[r["ber"] for n in names for r in pipe if r["name"] == n], marker_color=BLUE))
c6.plotly_chart(style(f, "E2: BER (0 means lossless extraction)", "BER"), width="stretch")

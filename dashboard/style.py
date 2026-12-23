"""Look of the dashboard only: colours, banner and cards. No measurement is made or changed here."""
from html import escape

import streamlit as st

BLUE, ORANGE, TEAL, MAGENTA = "#2563eb", "#ea580c", "#0d9488", "#c026d3"

CSS = """
<style>
html, body, [class*="css"] { font-family: "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; }
[data-testid="stAppViewContainer"] {
  background: radial-gradient(900px 420px at 100% -5%, #fde7f6 0, transparent 60%),
              radial-gradient(800px 420px at -5% 0%, #dbeafe 0, transparent 60%), #f8f9ff; }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 1200px; }
.hero { background: linear-gradient(115deg, #3730a3 0%, #6d28d9 48%, #be185d 100%); color: #fff;
  border-radius: 20px; padding: 26px 30px 22px; box-shadow: 0 14px 34px rgba(79,70,229,.28); margin-bottom: 14px; }
.hero h1 { color: #fff; font-size: 2rem; margin: 0 0 6px; padding: 0; letter-spacing: -.3px; }
.hero p { margin: 0 0 16px; color: #ede9fe; font-size: 1rem; }
.flow { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.flow span { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.35); border-radius: 999px;
  padding: 5px 13px; font-size: .82rem; font-weight: 600; }
.flow i { font-style: normal; opacity: .7; }
/* page switch and Hide / File choice as pills */
[data-testid="stMain"] [data-testid="stRadioGroup"] { gap: 10px; }
[data-testid="stMain"] [data-testid="stRadioOption"] { background: #fff; border: 1.5px solid #c7ccf8;
  border-radius: 999px; padding: 9px 22px; margin: 0; font-weight: 700; box-shadow: 0 3px 10px rgba(30,27,75,.06); }
[data-testid="stMain"] [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {
  display: none; }
[data-testid="stMain"] [data-testid="stRadioOption"][data-selected="true"] {
  background: linear-gradient(115deg, #4f46e5, #7c3aed); border-color: transparent; }
[data-testid="stMain"] [data-testid="stRadioOption"][data-selected="true"] p { color: #fff; }
[data-testid="stMetricValue"] { font-size: 1.65rem; font-weight: 700; }
[data-testid="stExpander"] details { background: #fff; border-radius: 14px; }
h2, h3 { color: #1e1b4b; }
[data-testid="stMain"] h3 { border-left: 6px solid #7c3aed; padding: 2px 0 2px 12px; border-radius: 3px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: 8px 0 16px; }
.card { background: #fff; border-radius: 16px; padding: 16px 18px; border: 1px solid #e6e9fb;
  border-top: 5px solid var(--c); box-shadow: 0 6px 18px rgba(30,27,75,.07); }
.card .k { font-size: .8rem; font-weight: 700; color: #4b4a78; text-transform: uppercase; letter-spacing: .6px; }
.card .v { font-size: 1.85rem; font-weight: 800; color: var(--c); line-height: 1.25; }
.card .s { font-size: .82rem; color: #5b5a86; }
[data-testid="stMetric"] { background: #fff; border: 1px solid #e6e9fb; border-left: 5px solid #2563eb;
  border-radius: 14px; padding: 12px 14px; box-shadow: 0 4px 14px rgba(30,27,75,.06); }
[data-testid="stColumn"]:nth-of-type(4n+2) [data-testid="stMetric"] { border-left-color: #c026d3; }
[data-testid="stColumn"]:nth-of-type(4n+3) [data-testid="stMetric"] { border-left-color: #0d9488; }
[data-testid="stColumn"]:nth-of-type(4n+4) [data-testid="stMetric"] { border-left-color: #ea580c; }
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] { background: linear-gradient(115deg, #4f46e5, #be185d); border: 0; color: #fff;
  font-weight: 700; padding: .55rem 1.6rem; box-shadow: 0 8px 18px rgba(79,70,229,.3); }
.stDownloadButton button { background: #fff; border: 1.5px solid #c7ccf8; color: #3730a3; font-weight: 600; }
[data-testid="stFileUploaderDropzone"] { background: #fff; border: 2px dashed #b4baf5; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(30,27,75,.06); }
[data-testid="stPlotlyChart"] { background: #fff; border-radius: 16px; border: 1px solid #e6e9fb; overflow: hidden; }
[data-testid="stTabs"] [role="tab"] { background: #fff; border: 1px solid #dfe3fb; border-radius: 12px;
  padding: 6px 16px; margin-right: 8px; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background: #eef1ff; border-color: #4f46e5; }
[data-testid="stTabs"] [role="tab"] p { font-weight: 700; }
</style>
"""

STEPS = ("ML-KEM key pair", "Encapsulate", "HKDF keys", "AES encrypt", "Hide in DCT (QIM)", "Extract + verify")


def header():
    st.markdown(CSS, unsafe_allow_html=True)
    flow = "<i>➜</i>".join("<span>%s</span>" % escape(s) for s in STEPS)
    st.markdown('<div class="hero"><h1>🔐 Post-Quantum Audio Steganography</h1>'
                "<p>A message is encrypted with keys from ML-KEM and hidden inside a sound file. "
                "Hide, extract and the System page run live on this computer; the Results page shows stored result files and says where each came from.</p>"
                '<div class="flow">%s</div></div>' % flow, unsafe_allow_html=True)


def cards(items):
    """items: (title, value, small note, colour)."""
    html = "".join('<div class="card" style="--c:%s"><div class="k">%s</div><div class="v">%s</div>'
                   '<div class="s">%s</div></div>' % (c, escape(k), escape(v), escape(s)) for k, v, s, c in items)
    st.markdown('<div class="cards">%s</div>' % html, unsafe_allow_html=True)

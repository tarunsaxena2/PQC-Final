"""Page "Status and docs": release readiness (scripts/readiness_v2.py), plus the Week 5 documents."""
import re
import subprocess
import sys

import streamlit as st

import pipeline as P
import style as UI

ROOT = P.ROOT
DOCS = [("Capacity (how much fits)", "docs/week5/capacity_v2.md"),
        ("Limitations", "docs/week5/limitations_v2.md"),
        ("Questions and answers for sir", "docs/week5/sir_qa.md"),
        ("Status for sir", "docs/week5/status_for_sir.md"),
        ("Audio layer status (Yatharth)", "docs/week5/yatharth_audio_status.md"),
        ("Work left by member", "docs/week5/remaining_by_member.md"),
        ("Container v2 integration", "docs/week5/container_v2_integration.md"),
        ("Audio interface v2", "docs/week5/audio_interface_v2.md"),
        ("Facade v2 specification", "docs/week5/facade_v2_spec.md")]
LINE = re.compile(r"^(DONE|OPEN)\s+(.*?)\s{2,}(\S+)\s*(.*)$")


def readiness():
    script = ROOT / "scripts" / "readiness_v2.py"
    if not script.exists():
        return None, "scripts/readiness_v2.py not found"
    r = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True, text=True, timeout=60)
    rows, tail = [], []
    for ln in r.stdout.splitlines():
        m = LINE.match(ln)
        if m:
            rows.append({"State": m.group(1), "Item": m.group(2), "Owner": m.group(3), "Note": m.group(4)})
        elif ln.strip():
            tail.append(ln.strip())
    return rows, "\n".join(tail) if rows else (r.stdout + r.stderr)[-500:]


def page():
    st.markdown("### Status and documents")
    st.caption("Release readiness is computed from the repository files and git state, not typed in.")
    rows, tail = readiness()
    if rows is None:
        st.error(tail)
    else:
        done = sum(r["State"] == "DONE" for r in rows)
        opn = [r for r in rows if r["State"] == "OPEN"]
        UI.cards([("Items done", "%d of %d" % (done, len(rows)), "incl. the final tag row", UI.TEAL),
                  ("Open", str(len(opn)), ", ".join(r["Item"][:28] for r in opn[:2]) or "nothing open", UI.ORANGE)])
        st.dataframe(rows, hide_index=True, width="stretch")
        st.code(tail)
    st.subheader("Documents")
    names = [n for n, p in DOCS if (ROOT / p).exists()]
    if not names:
        st.info("No Week 5 documents found.")
        return
    pick = st.selectbox("Document", names)
    path = ROOT / dict(DOCS)[pick]
    st.caption(str(path.relative_to(ROOT)))
    st.markdown(path.read_text(encoding="utf-8", errors="replace"))

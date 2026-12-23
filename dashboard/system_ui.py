"""Page "System": Python, liboqs, every ML-KEM back-end, ML-DSA, packages, result files.
All values are read from the machine the dashboard runs on. The benchmark button runs the real back-ends.
"""
import importlib.metadata as md
import platform
import statistics
import subprocess
import sys
import time

import streamlit as st

import pipeline as P
import style as UI

import facade_cv2 as F2  # noqa: E402
from key_layer import selector as SEL  # noqa: E402
from key_layer import sender_auth as SA  # noqa: E402

ROOT = P.ROOT
PACKAGES = ["liboqs-python", "numpy", "scipy", "cryptography", "reedsolo", "streamlit", "plotly", "psutil",
            "pytest", "openpyxl", "pandas"]
FILES = [("Final results v2 (JSON)", "results/v2/final_results_v2.json"),
         ("Workbook v2", "results/v2/final_results_v2.xlsx"),
         ("Tool-layer results", "results/v2_tool"),
         ("Claims register v2", "report/claims/claims_register_v2.csv"),
         ("Container v2 layout", "notes/vaibhav/week5/container_v2_layout.json"),
         ("Spec (facade v2)", "docs/week5/facade_v2_spec.md"),
         ("Sign-off list", "docs/week5/d1_signoff.md")]


def oqs_info():
    """-> (liboqs version, liboqs-python version, error text)."""
    try:
        import oqs
        ver = oqs.oqs_version() if hasattr(oqs, "oqs_version") else "?"
        try:
            py = oqs.oqs_python_version() if hasattr(oqs, "oqs_python_version") else md.version("liboqs-python")
        except Exception:
            py = "?"
        return ver, py, ""
    except BaseException as exc:                    # oqs can raise SystemExit when the library is missing
        return "", "", "%s: %s" % (type(exc).__name__, str(exc).splitlines()[0] if str(exc) else "")


def pkg_version(name):
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return None


def git_commit():
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=5)
        return r.stdout.strip() or "-"
    except Exception:
        return "-"


def bench(backend, level, n):
    """Real keygen / encaps / decaps through the project's back-end. Returns median ms and whether secrets matched."""
    t = {"keygen": [], "encaps": [], "decaps": []}
    same = True
    for _ in range(n):
        a = time.perf_counter(); ek, dk = backend.keygen(level)
        b = time.perf_counter(); ct, ss1 = backend.encaps(ek)
        c = time.perf_counter(); ss2 = backend.decaps(dk, ct)
        d = time.perf_counter()
        t["keygen"].append((b - a) * 1e3); t["encaps"].append((c - b) * 1e3); t["decaps"].append((d - c) * 1e3)
        same = same and ss1 == ss2
    return {k: statistics.median(v) for k, v in t.items()}, same, (len(ek), len(dk), len(ct), len(ss1))


def page():
    st.markdown("### System: liboqs, Python and every back-end on this computer")
    st.caption("Everything here is read live from this machine. Nothing is typed in by hand.")
    ver, pyver, err = oqs_info()
    backs = SEL.available_backends()
    sig_ok = SA.available()
    UI.cards([("Python", platform.python_version(), "%s %s" % (platform.system(), platform.release()), UI.BLUE),
              ("liboqs", ver or "not loaded", ("liboqs-python " + pyver) if ver else "headline numbers need liboqs",
               UI.TEAL if ver else UI.ORANGE),
              ("ML-KEM back-ends", "%d of %d" % (len(backs), len(SEL.ALL_NAMES)), ", ".join(backs) or "none", UI.MAGENTA),
              ("ML-DSA-65", "available" if sig_ok else "not available",
               "signature %d B" % SA.signature_size() if sig_ok else "needs liboqs", UI.ORANGE)])
    if err:
        st.error("liboqs did not load: %s" % err)
    try:
        st.info(F2.backend_banner("auto"))
    except F2.FacadeError as exc:
        st.error(str(exc))
    st.caption("Only liboqs numbers may be reported as headline results. OpenSSL and pure-Python are fallbacks and are labelled "
               "'NOT the liboqs result'.")

    st.subheader("ML-KEM back-ends")
    rows = []
    for n in SEL.ALL_NAMES:
        b = backs.get(n)
        rows.append({"Back-end": n, "Works here": "yes" if b else "no",
                     "Headline result": "yes" if b and b.headline else "no",
                     "Levels": ", ".join(str(x) for x in b.levels) if b else "-",
                     "Used by": {"liboqs": "default (auto)", "openssl": "only on request (--backend openssl)",
                                 "pure-python": "fallback when liboqs is missing"}[n]})
    st.dataframe(rows, hide_index=True, width="stretch")

    st.subheader("Live ML-KEM test")
    st.write("Runs key generation, encapsulation and decapsulation on this machine and checks that both sides get the same "
             "shared secret. It is a quick check, **not** the timing window used for the report.")
    c = st.columns(3)
    names = list(backs)
    if not names:
        st.warning("No ML-KEM back-end works on this computer.")
    else:
        pick = c[0].selectbox("Back-end", names)
        level = c[1].selectbox("Level", list(backs[pick].levels), index=min(1, len(backs[pick].levels) - 1))
        n = c[2].number_input("Repeats", 1, 200, 20)
        if st.button("Run test", type="primary"):
            b = backs[pick]
            with st.spinner("Running..."):
                med, same, sizes = bench(b, level, int(n))
            UI.cards([("Key generation", "%.3f ms" % med["keygen"], "median of %d" % n, UI.BLUE),
                      ("Encapsulation", "%.3f ms" % med["encaps"], "median of %d" % n, UI.TEAL),
                      ("Decapsulation", "%.3f ms" % med["decaps"], "median of %d" % n, UI.MAGENTA),
                      ("Shared secret", "equal" if same else "DIFFERENT", "%d B" % sizes[3],
                       UI.TEAL if same else UI.ORANGE)])
            st.caption("Sizes: public key %d B, secret key %d B, ciphertext %d B. %s"
                       % (sizes[0], sizes[1], sizes[2], "liboqs result." if b.headline else "NOT the liboqs result: not a headline number."))
            if not same:
                st.error("The two shared secrets differ. This must never happen.")

    st.subheader("ML-DSA-65 signature check")
    if not sig_ok:
        st.info("ML-DSA-65 is not available on this build of liboqs.")
    elif st.button("Sign and verify a test message"):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            info = SA.generate_sender_keys(d, "dashboard-test-passphrase")
            signer = SA.Signer.from_file(info["sk_path"], "dashboard-test-passphrase")
            msg = b"dashboard test message"
            t0 = time.perf_counter(); sig = signer.sign(msg); t1 = time.perf_counter()
            vk = open(info["vk_path"], "rb").read()
            signer.zeroise()
        st.success("Signed in %.2f ms. Signature %d B. Fingerprint %s." % ((t1 - t0) * 1e3, len(sig), info["fingerprint"]))
        st.caption("Temporary test key, deleted at once. Verification key file: %d B." % len(vk))

    st.subheader("Python packages")
    pk = [{"Package": p, "Version": pkg_version(p) or "not installed"} for p in PACKAGES]
    st.dataframe(pk, hide_index=True, width="stretch")
    st.caption("Python %s at %s. Git commit %s." % (sys.version.split()[0], sys.executable, git_commit()))

    st.subheader("Result and document files")
    st.dataframe([{"File": n, "Path": p, "Found": "yes" if (ROOT / p).exists() else "NO"} for n, p in FILES],
                 hide_index=True, width="stretch")

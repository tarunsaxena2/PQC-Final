"""Page "Overview": everything this project does, what is available on THIS computer, and how far the release is.
Only reads: it runs no hide / extract. Status values come from the real code and files, not from typed-in text.
"""
import platform

import streamlit as st

import pipeline as P
import style as UI

import facade_cv2 as F2  # noqa: E402  (pipeline put code/ on sys.path)
from key_layer.sender_auth import available as sig_available, signature_size  # noqa: E402

ROOT = P.ROOT

FEATURES = [
    ("Key layer", "ML-KEM-512/768/1024 key pairs (liboqs; OpenSSL and pure-Python fallbacks are labelled 'not the liboqs result')",
     "code/key_layer/", "Hide page"),
    ("Key layer", "Hybrid X25519 + ML-KEM-768 and simulated-QKD hybrid (BB84 simulation, NOT quantum security)",
     "code/key_layer/modes.py, bb84_sim.py", "Hide page (Mode); Decrypt page (QBER chart)"),
    ("Key layer", "Secret key stored encrypted with a passphrase (.dk.enc, scrypt); wrong passphrase is refused",
     "code/key_layer/dk_storage.py", "Decrypt page"),
    ("Key layer", "HKDF key derivation: AES key and the key that places data in the audio (fingerprints only, never the secrets)",
     "code/key_layer/keys_v2.py", "Hide page (key trace view) 'sender keys', Decrypt page 'keys'"),
    ("Container", "Container v1: magic + header, AES-128-CBC + HMAC or AES-GCM. Container v2: no magic, AES-256-GCM, signature inside",
     "code/container_crypto.py, container_header.py, container_v2.py", "Hide page (both views)"),
    ("Container", "Sender signature (ML-DSA-65) with pinned sender keys; wrong sender is refused",
     "code/key_layer/sender_auth.py", "Hide page (full tool view) (Sign), System page (test)"),
    ("Audio layer", "DCT + QIM embedding in 16-bit mono WAV, keyed placement, capacity check",
     "code/audio_layer/audio_core.py", "Hide page (key trace view)"),
    ("Audio layer", "v2: header at keyed positions, 50% embed limit, 16-bit mono check; optional Reed-Solomon error correction (--ecc)",
     "code/audio_layer/audio_v2.py, ecc_rs.py", "Hide page (full tool view) (ECC, ciphertext file)"),
    ("Measurements", "SNR, PSNR, SSIM, MSE, correlation, changed samples, BER, avalanche test, imperceptibility checks",
     "dashboard/metrics.py", "Decrypt page"),
    ("Measurements", "Compare three audios (original cover, stego, recovered hidden audio): computed parameters, charts, CSV and PDF",
     "dashboard/compare.py", "Compare 3 audios page"),
    ("Measurements", "Steganalysis check and signature check of the stego file",
     "dashboard/extras.py", "Decrypt page, Hide page 'Extra'"),
    ("Reports", "PDF report of one run",
     "dashboard/pdf_report.py", "Decrypt page"),
    ("Tool", "Command-line tool: keygen, sign-keygen, pin-add, hide, extract, capacity, selftest (exit codes 0 to 7)",
     "code/tool_cli_v2.py", "Hide page (full tool view) shows the exit code of each refused attack"),
    ("System", "liboqs and Python versions, every ML-KEM back-end, live KEM test, ML-DSA test, packages, result files",
     "dashboard/system_ui.py", "System page"),
    ("Results", "E1 key exchange, E2 pipeline, E8 container v2, tool-layer E5/E7/E9/E11, reference layer, claims register",
     "results/v2, results/v2_tool", "Results page"),
    ("Release", "Week 5 readiness table (computed) and the Week 5 documents: capacity, limitations, questions for sir",
     "scripts/readiness_v2.py, docs/week5", "Status and docs page"),
]

def page():
    st.markdown("### Overview: what this project does")
    st.caption("A message is encrypted with keys from ML-KEM (post-quantum) and hidden in a WAV file. This page lists every part, "
               "what works on this computer.")

    st.subheader("This computer")
    names = ("liboqs", "openssl", "pure-python")
    avail = []
    for n in names:
        try:
            F2.backend_banner(n)
            avail.append((n, True))
        except F2.FacadeError:
            avail.append((n, False))
    try:
        headline = F2.backend_banner("auto")
    except F2.FacadeError as exc:
        headline = str(exc)
    UI.cards([("Python", platform.python_version(), platform.system(), UI.BLUE),
              ("ML-KEM back-ends", "%d of 3" % sum(a for _, a in avail), ", ".join(n for n, a in avail if a) or "none", UI.TEAL),
              ("ML-DSA-65 signing", "available" if sig_available() else "not available",
               "signature %d B" % signature_size() if sig_available() else "needs liboqs", UI.MAGENTA),
              ("Audio clips", str(len(list((ROOT / "audio" / "carriers").glob("*.wav")))), "in audio/carriers", UI.ORANGE)])
    st.info(headline)
    if "NOT the liboqs" in headline:
        st.warning("liboqs is not available here: timings are not headline results.")

    st.subheader("Hide and extract: the steps")
    st.markdown(
        "**Hide:** ML-KEM encapsulate to the receiver public key → HKDF gives the AES key and the placement key → "
        "AES encrypt → build the container → place the bytes in the audio (DCT + QIM) → stego WAV.  \n"
        "**Extract:** read the container from the audio → decapsulate with the secret key (passphrase) → derive the same keys → "
        "decrypt and check integrity → release the file.")

    st.subheader("Security notes")
    st.table({"Question": ["ML-KEM against RSA, AES and DES", "Attacker knows the passphrase", "What the header shows", "How the header is protected"],
              "Short answer": [
                  "ML-KEM (lattice) has no known quantum attack; RSA falls to Shor; AES-256 keeps about 128-bit against Grover; DES (56-bit) is broken and not used.",
                  "The passphrase only opens the .dk.enc key file (scrypt). The attacker also needs that file and the stego file. He cannot sign as the sender.",
                  "Container v1: a fixed PQCS magic, level, mode and the KEM ciphertext in the clear. Container v2: no magic; the key blob is masked.",
                  "v2: no magic, key blob masked, placed at keyed positions, everything else in AES-256-GCM; optional Reed-Solomon. Limit: positions come from the public key, so this hides from a blind scan only."]})

    st.subheader("All functions")
    st.table({"Area": [f[0] for f in FEATURES], "What it does": [f[1] for f in FEATURES],
              "Code": [f[2] for f in FEATURES], "Where to see it": [f[3] for f in FEATURES]})

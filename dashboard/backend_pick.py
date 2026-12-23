"""Choice of the ML-KEM technique (back-end) for Hide pages. Only back-ends that work on this computer are offered."""
import streamlit as st

from key_layer import selector as SEL  # noqa: E402 (pipeline puts code/ on sys.path)

LABEL = {"liboqs": "liboqs (headline result)", "openssl": "OpenSSL (NOT the liboqs result)",
         "pure-python": "pure Python (NOT the liboqs result)"}


def pick(key, container=st):
    """Selectbox of working back-ends. Returns (name, levels). 'liboqs' first when present."""
    backs = SEL.available_backends()
    names = [n for n in SEL.ALL_NAMES if n in backs]
    if not names:
        container.error("No ML-KEM back-end works on this computer.")
        return "auto", (512, 768, 1024)
    name = container.selectbox("ML-KEM technique (back-end)", names, key=key, format_func=lambda n: LABEL[n],
                               help="liboqs is the real library and the only one whose numbers go in the report. "
                                    "The others are fallbacks.")
    if name != "liboqs":
        container.warning("Not liboqs: timings from this run are not headline results.")
    return name, backs[name].levels

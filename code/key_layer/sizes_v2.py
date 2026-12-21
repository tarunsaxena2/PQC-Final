"""Size model for the v2 byte table (Week 5 D4). Owner: Vaibhav Gautam.

Computes key, ciphertext, signature and container overhead sizes. The key, ciphertext and signature
sizes are fixed by FIPS 203 / FIPS 204. The container v2 field sizes are an ASSUMED layout that lives in
notes/vaibhav/week5/container_v2_layout.json: replace the numbers there with Uday's final container v2
spec (offset table) and re-run tools/e1_v2_rerun.py --table-only. Nothing here is measured; timings
come from the E1 rerun on the timing machine.
"""
from __future__ import annotations

import json
from pathlib import Path

from .sender_auth import SIG_ALGS

CAPACITY_20S_BYTES = 51_652      # the one capacity figure used everywhere (20 s clip)

# scheme -> (public key / receiver key file payload, ciphertext) in bytes
KEM_SIZES = {
    "ML-KEM-512": (800, 768),
    "ML-KEM-768": (1184, 1088),
    "ML-KEM-1024": (1568, 1568),
    "X25519+ML-KEM-768": (1216, 1120),
}

DEFAULT_LAYOUT = {
    "assumed": True,
    "note": "ASSUMED container v2 layout. Replace with the numbers of Uday's frozen container v2 spec.",
    "v1": {"magic": 4, "version": 1, "level": 1, "mode": 1, "body_len": 4, "cbc_iv": 16, "hmac_tag": 32},
    "v2": {"magic": 0, "version": 1, "level": 1, "mode": 1, "body_len": 4, "sig_len_prefix": 2,
           "gcm_nonce": 12, "gcm_tag": 16},
}


def load_layout(path=None) -> dict:
    if path is None or not Path(path).exists():
        return json.loads(json.dumps(DEFAULT_LAYOUT))
    return json.loads(Path(path).read_text(encoding="utf-8"))


def overhead_v1(kem_ct: int, layout: dict | None = None, cipher: str = "cbc") -> dict:
    """Container v1: plaintext magic, no signature. CBC adds 1 to 16 padding bytes on top (not counted)."""
    v = (layout or DEFAULT_LAYOUT)["v1"]
    header = v["magic"] + v["version"] + v["level"] + v["mode"] + kem_ct + v["body_len"]
    body = v["cbc_iv"] + v["hmac_tag"] if cipher == "cbc" else 12 + 16
    return {"header": header, "signature": 0, "body_fixed": body, "total": header + body,
            "pct_of_capacity": round(100 * (header + body) / CAPACITY_20S_BYTES, 2)}


def overhead_v2(kem_ct: int, sig_alg: str | None, layout: dict | None = None) -> dict:
    """Container v2 (AES-256-GCM): no magic, signature field with a length prefix, GCM nonce and tag."""
    v = (layout or DEFAULT_LAYOUT)["v2"]
    header = (v["magic"] + v["version"] + v["level"] + v["mode"] + kem_ct + v["body_len"]
              + v.get("flags", 0) + v.get("reserved", 0) + v.get("key_slot", 0) + v.get("sealed_len", 0))
    sig = (v["sig_len_prefix"] if v.get("sig_len_always") else 0) if sig_alg is None else v["sig_len_prefix"] + SIG_ALGS[sig_alg][3]
    body = v["gcm_nonce"] + v["gcm_tag"]
    total = header + sig + body
    return {"header": header, "signature": sig, "body_fixed": body, "total": total,
            "pct_of_capacity": round(100 * total / CAPACITY_20S_BYTES, 2)}


def signature_rows() -> list:
    rows = []
    for alg, (_id, vk, sk, sig) in SIG_ALGS.items():
        rows.append({"alg": alg, "vk": vk, "sk": sk, "sig": sig,
                     "sig_pct_of_capacity": round(100 * sig / CAPACITY_20S_BYTES, 2)})
    return rows


def byte_table_markdown(layout: dict | None = None, e1_rows: list | None = None, sig_rows_timing: list | None = None,
                        meta_line: str = "") -> str:
    layout = layout or DEFAULT_LAYOUT
    L = ["# v2 byte table (Week 5, Vaibhav)", "",
         "All sizes in bytes. Key, ciphertext and signature sizes are fixed by FIPS 203 / FIPS 204. "
         "The container v2 fields come from `notes/vaibhav/week5/container_v2_layout.json`"
         + (" (**ASSUMED layout: replace with Uday's final spec**)." if layout.get("assumed") else " (frozen spec)."), "",
         "## Signature sizes (ML-DSA, FIPS 204)", "",
         "| Algorithm | verification key | signing key | signature | signature as % of a 20 s clip (51,652 B) |",
         "|---|---|---|---|---|"]
    for r in signature_rows():
        L.append(f"| {r['alg']} | {r['vk']} | {r['sk']} | {r['sig']} | {r['sig_pct_of_capacity']} |")
    L += ["", "## Key exchange sizes", "",
          "| Scheme | public key / ek file | ciphertext | wire total (ek + ct) |", "|---|---|---|---|"]
    for n, (ek, ct) in KEM_SIZES.items():
        L.append(f"| {n} | {ek} | {ct} | {ek + ct} |")
    L += ["", "## Container overhead per message (fixed part, without CBC padding of 1 to 16 bytes)", "",
          "| Key exchange | v1 (plaintext magic, CBC + HMAC, no signature) | v2 without signature (GCM) | v2 with ML-DSA-44 | v2 with ML-DSA-65 (default) | v2 with ML-DSA-87 |",
          "|---|---|---|---|---|---|"]
    for n, (ek, ct) in KEM_SIZES.items():
        v1 = overhead_v1(ct, layout)
        cells = [f"{v1['total']} ({v1['pct_of_capacity']}%)"]
        for alg in (None, "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"):
            o = overhead_v2(ct, alg, layout)
            cells.append(f"{o['total']} ({o['pct_of_capacity']}%)")
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    L += ["", "Percentages are of the 51,652 B capacity of a 20 s clip. Reed-Solomon parity and the sync marker "
          "(Yatharth, V8-6) come on top and are not in this table.", ""]
    if e1_rows:
        L += ["## E1 v2 timing rows (liboqs, from the rerun)", "",
              "| Scheme | back-end | keygen ms | encaps ms | decaps ms | total ms (mean +- sd) | trials |", "|---|---|---|---|---|---|---|"]
        for r in e1_rows:
            L.append(f"| {r['scheme']} | {r['backend']} | {r['keygen_ms']:.3f} | {r['encaps_ms']:.3f} | {r['decaps_ms']:.3f} | "
                     f"{r['total_ms']:.3f} +- {r['total_std_ms']:.3f} | {r['trials']} |")
        L.append("")
    if sig_rows_timing:
        L += ["## ML-DSA timing rows (liboqs, from the rerun)", "",
              "| Algorithm | keygen ms | sign ms | verify ms | signature B | trials |", "|---|---|---|---|---|---|"]
        for r in sig_rows_timing:
            L.append(f"| {r['alg']} | {r['keygen_ms']:.3f} | {r['sign_ms']:.3f} | {r['verify_ms']:.3f} | {r['sig_bytes']} | {r['trials']} |")
        L.append("")
    if meta_line:
        L += [meta_line, ""]
    return "\n".join(L)

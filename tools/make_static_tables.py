r"""Table 4.1 (ML-KEM parameters and sizes) and Table 2.1 (BB84 vs ML-KEM) for the report.

    python tools\make_static_tables.py
Sizes come from the key layer code; the byte and qubit numbers in Table 2.1 come from the newest real E1 file.
Facts marked [NSA] / [NCSC] come from the QKD note part A: open those pages and confirm the wording before citing.
Writes report\tables\vaibhav_table_4_1.md and vaibhav_table_2_1.md.
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from key_layer import FIPS203_SIZES  # noqa: E402

TABLES = ROOT / "report" / "tables"
# FIPS 203 parameter sets: level -> (NIST category, k, eta1, eta2, du, dv); failure probability from the Kyber specification
PARAMS = {512: (1, 2, 3, 2, 10, 4, "2^-139"), 768: (3, 3, 2, 2, 10, 4, "2^-164"), 1024: (5, 4, 2, 2, 11, 5, "2^-174")}


def md(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


def table_4_1():
    rows = []
    for lv, (cat, k, e1, e2, du, dv, fail) in PARAMS.items():
        ek, dk, ct, ss = FIPS203_SIZES[lv]
        rows.append([f"ML-KEM-{lv}", cat, k, e1, e2, du, dv, ek, dk, ct, ss, fail])
    text = ("# Table 4.1 ML-KEM parameter sets and sizes\n\n"
            + md(["Parameter set", "NIST category", "k", "eta1", "eta2", "du", "dv", "ek (B)", "dk (B)", "ct (B)", "ss (B)",
                  "failure probability"], rows)
            + "\nParameters and sizes: FIPS 203. Failure probabilities are from the Kyber specification: VERIFY them against "
              "reference [20] before the report is final.\n")
    p = TABLES / "vaibhav_table_4_1.md"
    p.write_text(text, encoding="utf-8")
    return p


def newest_e1():
    hits = sorted(glob.glob(str(ROOT / "results" / "vaibhav" / "e1_*.json")), key=lambda p: (Path(p).stat().st_mtime, p))
    for p in reversed(hits):
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        if not d.get("meta", {}).get("dry_run"):
            return d
    return None


def table_2_1():
    d = newest_e1()
    if d is None:
        sys.exit("No real E1 result found: run E1 first (Table 2.1 uses its measured bytes).")
    rows = {(r["scheme"], r["backend"]): r for r in d["kex"]}
    pqc = rows.get(("ML-KEM-768", "liboqs")) or next(r for r in d["kex"] if r["scheme"] == "ML-KEM-768")
    qkd = next(r for r in d["kex"] if r["scheme"] == "BB84-sim")
    qb = qkd["b_qkd_bytes"]
    tab = [
        ["Special hardware", "dedicated quantum hardware and links [NSA, NCSC]", "none: runs on ordinary CPUs [NCSC]"],
        ["Distance", "limited by channel loss; trusted nodes beyond that (see QKD note part B)", "no distance limit; works over any network"],
        ["Authentication", "needs a separate quantum-resistant authentication of the classical channel [NCSC]",
         "the exchange alone does not authenticate: sign the public key with ML-DSA (demo in 6.12a)"],
        ["Bytes exchanged (measured here)",
         f"about {qb:.0f} B of classical traffic per exchange (mean, {qkd['trials']} trials, software simulation)",
         f"{pqc['wire_bytes']} B = public key {pqc['pk_bytes']} B + ciphertext {pqc['ct_bytes']} B (ML-KEM-768); more than BB84"],
        ["Photons / qubits (measured here)", f"{qkd.get('qubits', 2048)} qubits per session x {qkd.get('sessions', 0):.2f} sessions on average (simulated)", "none"],
        ["Cost and deployment", "special equipment raises infrastructure cost [NSA]; slow to deploy", "software update; library installation"],
        ["Trust and standards", "NSA does not recommend QKD for national security systems [NSA]; NCSC does not support it [NCSC]",
         "NIST FIPS 203 (August 2024) [1]"],
    ]
    text = ("# Table 2.1 BB84 (QKD) compared with ML-KEM\n\n" + md(["Aspect", "BB84 / QKD", "ML-KEM-768"], tab)
            + "\nPQC sends more bytes than the BB84 classical channel; its advantage is no quantum hardware, no distance limit "
              "and software deployment. The BB84 row is a software simulation, not quantum security. "
              "[NSA] and [NCSC] facts: confirm the wording on the NSA and NCSC pages before citing.\n")
    p = TABLES / "vaibhav_table_2_1.md"
    p.write_text(text, encoding="utf-8")
    return p


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    for p in (table_4_1(), table_2_1()):
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()

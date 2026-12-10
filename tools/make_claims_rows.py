r"""Claims-register rows for the key-layer numbers: every number in the report, and where it comes from.

    python tools\make_claims_rows.py
Reads the newest real E1, E2 and E4 files. Writes report\claims\vaibhav_claims_rows.csv with the columns
ID, section, claim, value, source (file and key), owner, status, old_run_flag. Status starts as 'open'.
"""
import csv
import glob
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def newest(prefix):
    hits = sorted(glob.glob(str(ROOT / "results" / "vaibhav" / f"{prefix}_*.json")), key=lambda p: (Path(p).stat().st_mtime, p))
    for p in reversed(hits):
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        if not d.get("meta", {}).get("dry_run"):
            return Path(p), d
    sys.exit(f"No real {prefix.upper()} file in results\\vaibhav.")


def main():
    (p1, e1), (p2, e2), (p4, e4) = newest("e1"), newest("e2"), newest("e4")
    rows = []

    def add(section, claim, value, src, key):
        rows.append([f"V{len(rows) + 1:03d}", section, claim, value, f"{src.name} :: {key}", "Vaibhav", "open", "no"])
    for r in e1["kex"]:
        tag = f"{r['scheme']} [{r['backend']}]"
        add("6.2", f"{tag} mean key-exchange time (ms, {r['trials']} trials)", f"{r['total_ms']:.3f} +- {r['total_std_ms']:.3f}",
            p1, f"kex[{r['scheme']},{r['backend']}].total_ms")
        add("6.3", f"{tag} wire bytes", r["wire_bytes"], p1, f"kex[{r['scheme']},{r['backend']}].wire_bytes")
        add("6.4", f"{tag} process memory delta (MiB)", r["proc_delta_mib"], p1, f"kex[{r['scheme']},{r['backend']}].proc_delta_mib")
    q = next(r for r in e1["kex"] if r["scheme"] == "BB84-sim")
    add("6.3, abstract", "BB84-sim classical traffic per exchange (B)", f"{q['b_qkd_bytes']:.1f}", p1, "kex[BB84-sim].b_qkd_bytes")
    rhos = [r["rho"] for r in e2["pipeline"]]
    add("abstract, 6.11", "key-exchange share of pipeline time rho: minimum", f"{min(rhos):.4f}", p2, "pipeline[*].rho")
    add("abstract, 6.11", "key-exchange share of pipeline time rho: maximum", f"{max(rhos):.4f}", p2, "pipeline[*].rho")
    tt = [r["t_total_ms"] for r in e2["pipeline"]]
    add("6.5", "end-to-end pipeline time range (ms)", f"{min(tt):.1f} to {max(tt):.1f}", p2, "pipeline[*].t_total_ms")
    for s in sorted({r["scheme"] for r in e2["pipeline"]}):
        w = statistics.fmean(r["wire_bytes"] for r in e2["pipeline"] if r["scheme"] == s)
        add("6.3, 6.5", f"{s} mean wire bytes across payload sizes", f"{w:.0f}", p2, f"pipeline[{s}].wire_bytes")
    ps = [r["psnr_db"] for r in e2["pipeline"]]
    add("6.5", "PSNR range over all E2 rows (dB)", f"{min(ps):.1f} to {max(ps):.1f}", p2, "pipeline[*].psnr_db")
    add("6.5", "all E2 round trips correct", all(r["ok"] for r in e2["pipeline"]), p2, "pipeline[*].ok")
    for r in e4["qber"]:
        add("6.7", f"E4 at QBER {r['qber_pct']}%: success rate / mean sessions",
            f"{100 * r['success_rate']:.0f}% / {r['sessions']:.2f}", p4, f"qber[{r['qber_pct']}].success_rate,sessions")
    add("6.7", "BB84 abort limit on the QBER estimate", e4["meta"].get("abort_qber"), p4, "meta.abort_qber")
    for lv, (ek, dk, ct, ss) in {512: (800, 1632, 768, 32), 768: (1184, 2400, 1088, 32), 1024: (1568, 3168, 1568, 32)}.items():
        add("4.1, Table 4.1", f"ML-KEM-{lv} sizes ek / dk / ct / ss (B)", f"{ek} / {dk} / {ct} / {ss}", p1, "FIPS 203 (code: key_layer.FIPS203_SIZES)")
    m = e1["meta"]
    add("Table 4.2", "machine, Python, liboqs and package versions",
        f"{m['cpu']}; Python {m['python']}; liboqs {m.get('liboqs_version')}; cryptography {m['cryptography']}; numpy {m['numpy']}; "
        f"scipy {m['scipy']}; psutil {m['psutil']}", p1, "meta")
    out = ROOT / "report" / "claims" / "vaibhav_claims_rows.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ID", "section", "claim", "value", "source", "owner", "status", "old_run_flag"])
        w.writerows(rows)
    print(f"wrote {out.relative_to(ROOT)} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

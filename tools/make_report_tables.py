r"""Build the report tables (markdown) and figures (PNG) for E1, E2 and E4 straight from the result files.

    python tools\make_report_tables.py                      # newest e1_/e2_/e4_ files in results\vaibhav
    python tools\make_report_tables.py --e1 a.json --e2 b.json --e4 c.json
Writes report/tables/vaibhav_*.md and report/figures/vaibhav_*.png. Nothing is typed by hand: every number is
read from the JSON. Dry-run files are refused. Only liboqs rows are headline rows; others are labelled.
Figures: black-and-white friendly (different markers and line styles, no colour needed).
"""
import argparse
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES, FIGS = ROOT / "report" / "tables", ROOT / "report" / "figures"
LABEL = {"liboqs": "liboqs (headline)", "openssl": "OpenSSL (not headline)", "pure": "pure-Python (validation only)",
         "simulation": "simulation"}


def newest(pattern):
    hits = sorted(glob.glob(str(ROOT / "results" / "vaibhav" / pattern)))
    return hits[-1] if hits else None


def load(path, what):
    if not path or not Path(path).is_file():
        sys.exit(f"No {what} result file found. Run the experiment first (python tools\\{what.lower()}_*.py) or pass --{what.lower()}.")
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("meta", {}).get("dry_run"):
        sys.exit(f"{path} is a DRY RUN file, not data.")
    return d


def md(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def f(x, n=3):
    return "-" if x is None else f"{x:.{n}f}"


def meta_line(meta):
    return (f"Machine: {meta['cpu']}, {meta['cores_physical']} cores, {meta['ram_gib']} GiB; {meta['platform']}; "
            f"Python {meta['python']}; liboqs {meta.get('liboqs_version')}; cryptography {meta['cryptography']}; "
            f"power plan {meta['power_plan']}; run {meta['date']}.")


def write(name, title, meta, body, note=""):
    TABLES.mkdir(parents=True, exist_ok=True)
    p = TABLES / name
    p.write_text(f"# {title}\n\n{body}\n{note}\n\n{meta_line(meta)}\n", encoding="utf-8")
    return p


def e1_tables(d):
    rows, meta = d["kex"], d["meta"]
    t = md(["Scheme", "Back-end", "keygen (ms)", "encaps (ms)", "decaps (ms)", "total mean (ms)", "total sd (ms)", "trials"],
           [[r["scheme"], LABEL.get(r["backend"], r["backend"]), f(r["keygen_ms"]), f(r["encaps_ms"]), f(r["decaps_ms"]),
             f(r["total_ms"]), f(r["total_std_ms"]), r["trials"]] for r in rows])
    out = [write("vaibhav_e1_latency.md", "E1 key-exchange latency", meta, t,
                 "Timing: time.perf_counter, 3 warm-ups, population standard deviation. liboqs rows create a new liboqs "
                 "context per call (as in the team script), so liboqs vs OpenSSL is not a pure library comparison.")]
    t = md(["Scheme", "Back-end", "public key (B)", "ciphertext (B)", "wire total (B)", "B_PQC (B)", "B_QKD classical (B)",
            "wire % of 16 KiB"],
           [[r["scheme"], LABEL.get(r["backend"], r["backend"]), r["pk_bytes"], r["ct_bytes"], r["wire_bytes"],
             r["b_pqc_bytes"], f(r.get("b_qkd_bytes"), 1), f(100.0 * r["wire_bytes"] / 16384, 2)] for r in rows])
    out.append(write("vaibhav_e1_bytes.md", "E1 sizes and communication overhead", meta, t,
                     "PQC sends more bytes than the BB84 classical channel; its advantage is no quantum hardware, no "
                     "distance limit and software deployment."))
    t = md(["Scheme", "Back-end", "tracemalloc peak (KiB)", "process baseline (MiB)", "process peak (MiB)", "delta (MiB)", "kind"],
           [[r["scheme"], LABEL.get(r["backend"], r["backend"]), f(r["peak_mem_kib"], 1), f(r["proc_baseline_mib"], 2),
             f(r["proc_peak_mib"], 2), f(r["proc_delta_mib"], 2), r["proc_mem_kind"]] for r in rows])
    out.append(write("vaibhav_e1_memory.md", "E1 memory", meta, t,
                     "tracemalloc sees only the Python heap; native liboqs memory shows only in the process-level figure. "
                     "delta = peak_wset after the trials minus the idle baseline of the same fresh process."))
    return out


def e2_tables(d):
    rows, meta = d["pipeline"], d["meta"]
    t = md(["Scheme", "Payload (KiB)", "key exchange (ms)", "KDF (ms)", "encrypt+MAC / verify+decrypt (ms)", "embed (ms)",
            "extract (ms)", "total mean (ms)", "total sd (ms)", "rho", "trials"],
           [[r["scheme"], r["payload_bytes"] // 1024, f(r["t_kx_ms"], 3), f(r["t_kdf_ms"], 3), f(r["t_aes_ms"], 2),
             f(r["t_embed_ms"], 1), f(r["t_extract_ms"], 1), f(r["t_total_ms"], 1), f(r["t_total_std_ms"], 1),
             f(r["rho"], 4), r["trials"]] for r in rows])
    out = [write("vaibhav_e2_stages.md", "E2 end-to-end pipeline: time per stage", meta, t,
                 "rho = key-exchange time / total time. Real layers: key layer, container v1 (CBC + HMAC), audio layer.")]
    t = md(["Scheme", "Payload (KiB)", "wire (B)", "wire % of payload", "wire % of 16 KiB", "PSNR (dB)", "SNR (dB)", "BER",
            "capacity used (%)", "tracemalloc peak (MiB)", "process delta (MiB)", "ok"],
           [[r["scheme"], r["payload_bytes"] // 1024, f(r["wire_bytes"], 0), f(r["wire_pct_payload"], 1), f(r["wire_pct_16kib"], 1),
             f(r["psnr_db"], 1), f(r["snr_db"], 1), f(r["ber"], 6), f(r["util_pct"], 1), f(r["pipeline_peak_mib"], 2),
             f(r["proc_delta_mib"], 2), r["ok"]] for r in rows])
    out.append(write("vaibhav_e2_quality_bytes.md", "E2 wire bytes, quality and memory", meta, t,
                     "QKD row embeds an 11-byte header (no KEM ciphertext). Hybrid = ML-KEM-768 + BB84-sim benchmark scheme."))
    return out


def e4_table(d):
    rows, meta = d["qber"], d["meta"]
    t = md(["QBER (%)", "time (ms)", "sifted bits", "leaked bits", "classical bytes", "sessions", "success rate", "trials"],
           [[f(r["qber_pct"], 1), f(r["time_ms"], 2), f(r["sifted"], 0), f(r["leaked"], 0), f(r["classical_bytes"], 0),
             f(r["sessions"], 2), f"{100 * r['success_rate']:.0f}%", r["trials"]] for r in rows])
    return [write("vaibhav_e4_qber.md", "E4 BB84 QBER sweep", meta, t,
                  f"{meta.get('qubits_per_session')} qubits per session, abort above {meta.get('abort_qber')}, up to "
                  f"{meta.get('max_sessions')} sessions. This is a software simulation, not quantum security.")]


def figures(e1, e2, e4):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIGS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.linestyle": ":"})
    out = []
    if e4:
        r = e4["qber"]
        x = [p["qber_pct"] for p in r]
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.plot(x, [100 * p["success_rate"] for p in r], "ko-", label="success rate (%)")
        ax.set_xlabel("channel QBER (%)")
        ax.set_ylabel("success rate (%)")
        ax2 = ax.twinx()
        ax2.plot(x, [p["sessions"] for p in r], "ks--", mfc="white", label="mean sessions")
        ax2.set_ylabel("mean sessions")
        ax.axvline(11, color="gray", lw=1)
        ax.annotate("abort limit 11%", (11, 50), rotation=90, va="center", ha="right")
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="center left")
        fig.tight_layout()
        p = FIGS / "vaibhav_e4_qber.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        out.append(p)
    if e2:
        rows = e2["pipeline"]
        schemes = list(dict.fromkeys(r["scheme"] for r in rows))
        marks = ["o-", "s--", "^-.", "d:"]
        for key, ylabel, name in (("t_total_ms", "total pipeline time (ms)", "vaibhav_e2_time.png"),
                                  ("rho", "key-exchange share rho", "vaibhav_e2_rho.png")):
            fig, ax = plt.subplots(figsize=(6, 3.6))
            for s, m in zip(schemes, marks):
                pts = [(r["payload_bytes"] // 1024, r[key]) for r in rows if r["scheme"] == s]
                ax.plot(*zip(*pts), m, color="black", mfc="white", label=s)
            ax.set_xlabel("payload (KiB)")
            ax.set_ylabel(ylabel)
            ax.set_xscale("log", base=2)
            ax.set_xticks([p for p in sorted({r["payload_bytes"] // 1024 for r in rows})])
            ax.set_xticklabels([str(p) for p in sorted({r["payload_bytes"] // 1024 for r in rows})])
            if key == "rho":
                ax.set_ylim(bottom=0)
            ax.legend(fontsize=8)
            fig.tight_layout()
            p = FIGS / name
            fig.savefig(p, dpi=200)
            plt.close(fig)
            out.append(p)
    if e1:
        lq = [r for r in e1["kex"] if r["backend"] in ("liboqs", "simulation") or r["scheme"].startswith("Hybrid")]
        fig, ax = plt.subplots(figsize=(6.5, 3.6))
        names = [r["scheme"].replace("Hybrid(ML-KEM-768+BB84-sim)", "Hybrid\n(768+BB84)").replace("X25519+ML-KEM-768", "X25519+\nML-KEM-768") for r in lq]
        ax.bar(range(len(lq)), [r["total_ms"] for r in lq], yerr=[r["total_std_ms"] for r in lq], color="white",
               edgecolor="black", hatch="//", capsize=3)
        ax.set_xticks(range(len(lq)))
        ax.set_xticklabels(names, fontsize=8)
        ax.set_ylabel("key-exchange time (ms)")
        ax.set_title("liboqs (headline) and simulation rows", fontsize=9)
        fig.tight_layout()
        p = FIGS / "vaibhav_e1_latency.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e1")
    ap.add_argument("--e2")
    ap.add_argument("--e4")
    a = ap.parse_args()
    e1, e2, e4 = (load(a.e1 or newest("e1_*.json"), "E1"), load(a.e2 or newest("e2_*.json"), "E2"),
                  load(a.e4 or newest("e4_*.json"), "E4"))
    made = e1_tables(e1) + e2_tables(e2) + e4_table(e4) + figures(e1, e2, e4)
    for p in made:
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()

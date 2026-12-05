from pathlib import Path
p = Path("code/pqc_stego_benchmark.py")
s = p.read_text(encoding="utf-8")

HELPER = '''def _proc_peak_mib():
    """Process-level peak working set in MiB (Windows peak_wset), None if psutil is missing."""
    try:
        import psutil
        mi = psutil.Process().memory_info()
        return getattr(mi, "peak_wset", mi.rss) / 2**20
    except Exception:
        return None


_PROC_BASELINE_MIB = _proc_peak_mib()   # idle baseline: measured when the module is loaded


def add_v7_fields(res, mem_mode="in-process"):
    """V7-5 / V7-6 columns. Safe to call twice (never overwrites a value that is already set)."""
    peak = _proc_peak_mib()
    for p in res.get("pipeline", []):
        tot = p.get("t_total_ms") or 0
        pay = p.get("payload_bytes") or 0
        wire = p.get("wire_bytes") or 0
        p.setdefault("rho", (p["t_kx_ms"] / tot) if tot else None)
        p.setdefault("wire_pct_payload", (100.0 * wire / pay) if pay else None)
        p.setdefault("wire_pct_16kib", 100.0 * wire / 16384)
        p.setdefault("proc_baseline_mib", _PROC_BASELINE_MIB)
        p.setdefault("proc_delta_mib", (max(0.0, peak - _PROC_BASELINE_MIB)
                                        if peak is not None and _PROC_BASELINE_MIB is not None else None))
        p.setdefault("mem_mode", mem_mode)
    for x in res.get("kex", []):
        name = str(x.get("scheme", ""))
        x.setdefault("b_pqc_bytes", x.get("wire_bytes") if name.startswith("ML-KEM") else None)
        x.setdefault("b_qkd_bytes", x.get("wire_bytes") if name.startswith("BB84") else None)
        x.setdefault("proc_peak_mib", peak)
        x.setdefault("mem_mode", mem_mode)


def save_excel(res, path):
    add_v7_fields(res)'''

edits = [
    ('"snr_db", "psnr_db", "ber", "ok", "pipeline_peak_mib"]',
     '"snr_db", "psnr_db", "ber", "ok", "pipeline_peak_mib",\n          "rho", "wire_pct_payload", "wire_pct_16kib", "proc_baseline_mib", "proc_delta_mib", "mem_mode"]'),
    ('"peak_mem_kib", "trials"]',
     '"peak_mem_kib", "trials",\n         "b_pqc_bytes", "b_qkd_bytes", "proc_peak_mib", "mem_mode"]'),
    ('def save_excel(res, path):', HELPER),
]
for old, new in edits:
    n = s.count(old)
    if n != 1:
        raise SystemExit("STOP: expected 1 match, found %d for: %s" % (n, old[:50]))
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("patched OK")

"""Shared pieces for the Week 3 runs (E1 key exchange, E4 QBER sweep) and the JSON format.

Format: Tarun's e1_e4_json_format.md (same names as the workbook sheets KeyExchange and QBER_Sweep).
Timing method matches the team benchmark script: time.perf_counter per stage, one warm-up
(here 3), population standard deviation. Units: ms, bytes, MiB. Never writes secrets.
"""
from __future__ import annotations

import gc
import json
import platform
import re
import statistics
import subprocess
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

import numpy as np

from .bb84_sim import bb84_exchange
from .interface import FIPS203_SIZES, KeyLayerError, derive_keys
from .selector import available_backends, select_backend

MiB = 1024 * 1024
JSON_BACKEND = {"liboqs": "liboqs", "openssl": "openssl", "pure-python": "pure"}
BANNED_KEYS = {"sk", "ss", "ikm", "key", "k_aes", "k_perm", "k_mac", "dk", "secret", "password",
               "passphrase", "private_key"}
E1_ROW_KEYS = ["scheme", "backend", "pk_bytes", "sk_bytes", "ct_bytes", "wire_bytes", "ss_bytes",
               "keygen_ms", "encaps_ms", "decaps_ms", "total_ms", "total_std_ms", "peak_mem_kib",
               "trials", "b_pqc_bytes", "proc_baseline_mib", "proc_peak_mib", "proc_delta_mib",
               "proc_mem_kind", "mem_mode"]
E4_ROW_KEYS = ["qber_pct", "time_ms", "sifted", "leaked", "classical_bytes", "sessions", "success_rate", "trials"]
META_KEYS = ["date", "python", "platform", "cpu", "cores_physical", "cores_logical", "ram_gib",
             "cryptography", "numpy", "scipy", "psutil", "liboqs_python", "liboqs", "liboqs_version",
             "backend_filter", "mem_mode", "power_plan"]
E4_POINTS_PCT = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 9.0, 11.0, 13.0]   # Tarun's 8 points plus 0 and 13
E4_QUBITS = 8192          # qber_sweep_qubits in the benchmark script
BB84_QUBITS, BB84_QBER = 2048, 0.02      # qkd_qubits and qber in the benchmark script


def mean_std(vals):
    vals = [float(v) for v in vals]
    return statistics.fmean(vals), (statistics.pstdev(vals) if len(vals) > 1 else 0.0)


# ---------------------------------------------------------------- secrets guard
def validate_no_secrets(obj, path="$"):
    """Raise ValueError if a banned key name or any bytes value appears anywhere in obj."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in BANNED_KEYS:
                raise ValueError(f"banned key name {k!r} at {path}")
            validate_no_secrets(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            validate_no_secrets(v, f"{path}[{i}]")
    elif isinstance(obj, (bytes, bytearray, memoryview)):
        raise ValueError(f"raw bytes value at {path}")


def write_json(path, obj):
    validate_no_secrets(obj)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


# ---------------------------------------------------------------- machine facts
def _ps(cmd):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=25)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def cpu_name():
    if sys.platform == "win32":
        n = _ps("(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)")
        if n:
            return re.sub(r"\s+", " ", n)
    return platform.processor() or platform.machine()


def power_plan():
    if sys.platform != "win32":
        return "n/a (not Windows)"
    try:
        out = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, timeout=15).stdout
        m = re.search(r"\(([^)]+)\)\s*$", out.strip())
        return m.group(1) if m else (out.strip() or "unknown")
    except Exception:
        return "unknown"


def _ver(mod):
    try:
        return __import__(mod).__version__
    except Exception:
        return None


def collect_meta(backend_filter="all", dry_run=False):
    import psutil
    oqs_ver = oqs_py = None
    try:
        from key_layer.oqs_probe import load_oqs
        oqs = load_oqs()
        oqs_ver, oqs_py = oqs.oqs_version(), oqs.oqs_python_version()
    except Exception:
        pass
    meta = dict(
        date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), python=platform.python_version(),
        platform=platform.platform(), cpu=cpu_name(),
        cores_physical=psutil.cpu_count(logical=False), cores_logical=psutil.cpu_count(logical=True),
        ram_gib=round(psutil.virtual_memory().total / 1024 ** 3, 2),
        cryptography=_ver("cryptography"), numpy=np.__version__, scipy=_ver("scipy"), psutil=psutil.__version__,
        liboqs_python=oqs_py, liboqs=oqs_ver is not None, liboqs_version=oqs_ver,
        backend_filter=backend_filter, mem_mode="isolated", power_plan=power_plan(),
        windows_version=platform.version(), timing="time.perf_counter, warm-ups first, population stdev",
        sk_bytes_note="sk_bytes is the FIPS 203 dk size; OpenSSL keeps a 64-byte seed instead",
        wrapper_note="rows use key_layer back-ends (liboqs: a new liboqs context per call, as in the team script)",
        dry_run=bool(dry_run))
    return meta


def preflight():
    """Checks for a quiet timing machine. Returns a list of warning strings (empty = clean)."""
    import psutil
    w = []
    pp = power_plan()
    if sys.platform == "win32" and not re.search(r"high performance|ultimate performance", pp, re.I):
        w.append(f"power plan is '{pp}', not High performance")
    try:
        b = psutil.sensors_battery()
        if b is not None and not b.power_plugged:
            w.append("laptop is running on battery")
    except Exception:
        pass
    load = psutil.cpu_percent(interval=3)
    if load > 15:
        w.append(f"CPU is {load:.0f}% busy while idle: close other apps")
    return w


# ---------------------------------------------------------------- memory
def mem_snapshot():
    """(kind, MiB). 'peak_wset' on Windows (process-lifetime peak), else current RSS."""
    import psutil
    mi = psutil.Process().memory_info()
    if hasattr(mi, "peak_wset"):
        return "peak_wset", mi.peak_wset / MiB
    return "rss", mi.rss / MiB


def tracemalloc_peak_kib(fn):
    tracemalloc.start()
    tracemalloc.reset_peak()
    fn()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 1024.0


# ---------------------------------------------------------------- E1 rows
def _tm(fn, *a):
    t = time.perf_counter()
    r = fn(*a)
    return r, (time.perf_counter() - t) * 1e3


def schemes_and_backends():
    """List of (scheme, backend name) pairs for E1 on this machine."""
    have = available_backends()
    out = []
    for level in (512, 768, 1024):
        for n in ("liboqs", "openssl", "pure-python"):
            if n in have and level in have[n].levels:
                out.append((f"ML-KEM-{level}", n))
    for n in ("liboqs", "openssl", "pure-python"):
        if n in have and 768 in have[n].levels:
            out.append(("X25519+ML-KEM-768", n))
    out.append(("BB84-sim", "simulation"))
    if "liboqs" in have:
        out.append(("Hybrid(ML-KEM-768+BB84-sim)", "liboqs"))
    else:
        out.append(("Hybrid(ML-KEM-768+BB84-sim)", "pure-python"))
    return out


def run_kex_row(scheme, backend, trials, warmups=3, seed=2026):
    """One E1 row, measured in THIS process (the runner starts a fresh process per row)."""
    from . import hybrid_x25519 as H
    gc.collect()
    level = int(scheme.split("-")[-1]) if scheme.startswith("ML-KEM-") else 768
    b = select_backend(backend, level) if scheme != "BB84-sim" else None
    if scheme.startswith("ML-KEM-"):
        ops = (lambda: b.keygen(level), lambda ek: b.encaps(ek), lambda dk, ct: b.decaps(dk, ct))
        pk_n, sk_n, ct_n, ss_n = FIPS203_SIZES[level]
    elif scheme == "X25519+ML-KEM-768":
        ops = (lambda: H.keygen(b), lambda ek: H.encaps(ek, b), lambda dk, ct: H.decaps(dk, ct, b))
        pk_n, sk_n, ct_n, ss_n = 1184 + 32, 2400 + 32, 1088 + 32, 32
    elif scheme.startswith("Hybrid("):
        ops = (lambda: b.keygen(level), lambda ek: b.encaps(ek), lambda dk, ct: b.decaps(dk, ct))
        pk_n, sk_n, ct_n, ss_n = FIPS203_SIZES[768]
    elif scheme == "BB84-sim":
        pk_n = sk_n = ct_n = 0
        ss_n = 16
    else:
        raise KeyLayerError(f"unknown scheme {scheme}")
    rng = np.random.default_rng(seed)

    def one_trial():
        """-> (keygen, encaps, decaps, extra_ms, qkd_stats) in ms"""
        if scheme == "BB84-sim":
            (k, st), t = _tm(bb84_exchange, BB84_QUBITS, BB84_QBER, rng)
            return 0.0, 0.0, 0.0, t, st
        (ek, dk), a = _tm(ops[0])
        (ct, ss1), c = _tm(ops[1], ek)
        ss2, d = _tm(ops[2], dk, ct)
        if bytes(ss1) != bytes(ss2):
            raise RuntimeError("key agreement failed inside the benchmark")
        extra, st = 0.0, None
        if scheme.startswith("Hybrid("):
            (k, st), t = _tm(bb84_exchange, BB84_QUBITS, BB84_QBER, rng)
            _, t2 = _tm(derive_keys, bytes(ss1), k if k is not None else b"\x00" * 16)
            extra = t + t2
        return a, c, d, extra, st

    kind0, base_mib = mem_snapshot()                       # idle baseline (imports done, nothing run)
    for _ in range(warmups):
        one_trial()
    kg, en, de, ex, sts, tot = [], [], [], [], [], []
    for _ in range(trials):
        a, c, d, e, st = one_trial()
        kg.append(a); en.append(c); de.append(d); ex.append(e); tot.append(a + c + d + e)
        if st is not None:
            sts.append(st)
    kind1, peak_mib = mem_snapshot()
    mem_kib = tracemalloc_peak_kib(one_trial)              # after the process-level peak is read
    t_mean, t_std = mean_std(tot)
    row = dict(scheme=scheme, backend=JSON_BACKEND.get(backend, backend),
               pk_bytes=pk_n, sk_bytes=sk_n, ct_bytes=ct_n, wire_bytes=pk_n + ct_n, ss_bytes=ss_n,
               keygen_ms=mean_std(kg)[0], encaps_ms=mean_std(en)[0], decaps_ms=mean_std(de)[0],
               total_ms=t_mean, total_std_ms=t_std, peak_mem_kib=mem_kib, trials=trials,
               b_pqc_bytes=pk_n + ct_n,
               proc_baseline_mib=round(base_mib, 2), proc_peak_mib=round(peak_mib, 2),
               proc_delta_mib=round(max(0.0, peak_mib - base_mib), 2) if kind1 == "peak_wset" else None,
               proc_mem_kind=kind1, mem_mode="isolated")
    if sts:
        qb = statistics.fmean(s["classical_bytes"] for s in sts)
        row["b_qkd_bytes"] = round(qb, 1)
        row["qubits"] = BB84_QUBITS
        row["sessions"] = statistics.fmean(s["sessions"] for s in sts)
        if scheme == "BB84-sim":
            row["wire_bytes"] = int(qb)
        else:
            row["bb84_ms"] = mean_std(ex)[0]
            row["wire_bytes"] = int(pk_n + ct_n + qb)
    return row


# ---------------------------------------------------------------- E4
def run_qber_sweep(trials, points_pct=None, qubits=E4_QUBITS, seed=2026, log=print):
    rows = []
    for q in (points_pct if points_pct is not None else E4_POINTS_PCT):
        rng = np.random.default_rng(seed + int(round(q * 100)))
        res = []
        for _ in range(trials):
            (k, st), t = _tm(bb84_exchange, qubits, q / 100.0, rng)
            res.append((t, st))
        row = dict(qber_pct=q, time_ms=statistics.fmean(t for t, _ in res),
                   sifted=statistics.fmean(s["sifted"] for _, s in res),
                   leaked=statistics.fmean(s["leaked"] for _, s in res),
                   classical_bytes=statistics.fmean(s["classical_bytes"] for _, s in res),
                   sessions=statistics.fmean(s["sessions"] for _, s in res),
                   success_rate=sum(1 for _, s in res if s["ok"]) / len(res), trials=trials,
                   time_std_ms=mean_std([t for t, _ in res])[1])
        rows.append(row)
        log(f"  QBER {q:5.1f}%: {row['time_ms']:8.1f} ms, sessions {row['sessions']:.2f}, success {row['success_rate']:.0%}")
    return rows


def machine_label(arg=None):
    return re.sub(r"[^a-z0-9]+", "-", (arg or "vaibhav-laptop").lower()).strip("-")

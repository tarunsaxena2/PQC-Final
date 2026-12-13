r"""E2 end-to-end pipeline benchmark on the REAL layers (key layer + Uday's container + Yatharth's audio).

    python tools\e2_pipeline.py --dry-run
    python tools\e2_pipeline.py --machine vaibhav-laptop            # real run, in the booked window
    python tools\e2_pipeline.py --carrier audio\carriers\speech1.wav
Four schemes (QKD BB84-sim, PQC-768, PQC-1024, Hybrid = ML-KEM-768 + BB84-sim) at 1 / 4 / 8 / 16 / 32 KiB.
One fresh process per scheme. Per stage: key exchange, key derivation, encrypt + MAC and verify + decrypt,
embed, extract. Output: results/vaibhav/e2_<machine>_<yyyymmdd>.json with a `pipeline` list (row keys of the
workbook's Pipeline sheet plus the v7 columns rho, wire_pct_payload, wire_pct_16kib, proc_baseline_mib,
proc_peak_mib, proc_delta_mib, mem_mode) and `pipeline_raw` (every trial). No secrets are written.
Notes: the QKD row embeds an 11-byte header (no KEM ciphertext); Hybrid is the ML-KEM + BB84 benchmark scheme.
"""
import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from audio_layer import audio_core as A  # noqa: E402
from container_crypto import body_length, pack_bytes, unpack_bytes  # noqa: E402
from container_header import MODE_PQC, MODE_HYBRID_QKDSIM, PREFIX_LEN, Header, header_encode  # noqa: E402
from key_layer import benchlib as B  # noqa: E402
from key_layer import derive_keys  # noqa: E402
from key_layer.bb84_sim import bb84_exchange  # noqa: E402
from key_layer.interface import HKDF_INFO  # noqa: E402
from key_layer.selector import select_backend  # noqa: E402

SCHEMES = [("QKD", 768), ("PQC", 768), ("PQC", 1024), ("HYBRID", 768)]
LEVEL_CODE = {512: 1, 768: 2, 1024: 3}
PAYLOAD_KB = [1, 4, 8, 16, 32]
KIB16 = 16 * 1024
FULL_KEYS = ["scheme", "backend", "payload_bytes", "embedded_bits", "capacity_bits", "util_pct", "wire_bytes",
             "t_kx_ms", "t_kdf_ms", "t_aes_ms", "t_embed_ms", "t_extract_ms", "t_total_ms", "t_total_std_ms",
             "snr_db", "psnr_db", "ber", "ok", "pipeline_peak_mib", "rho", "wire_pct_payload", "wire_pct_16kib",
             "proc_baseline_mib", "proc_peak_mib", "proc_delta_mib", "proc_mem_kind", "mem_mode", "trials"]


def label(scheme, level):
    return {"QKD": "QKD (BB84-sim)", "PQC": f"PQC (ML-KEM-{level})",
            "HYBRID": f"Hybrid (ML-KEM-{level} + BB84-sim)"}[scheme]


def make_synthetic_audio(seconds=20, fs=44100, seed=1):          # same signal as the team benchmark script
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * fs)) / fs
    sig = np.zeros_like(t)
    for f0, a in [(220, .30), (440, .22), (660, .15), (1320, .08), (2640, .05)]:
        sig += a * np.sin(2 * np.pi * f0 * t + rng.random() * 6.28)
    sig *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t)
    noise = np.convolve(rng.normal(0, 1, t.size), np.ones(8) / 8, mode="same") * 0.05
    return np.clip((sig + noise) / 1.2 * 0.6 * 32767, -32768, 32767).astype(np.int16)


def make_payload(n, seed=7):
    rng = np.random.default_rng(seed)
    words = [b"secret", b"report", b"quantum", b"lattice", b"audio", b"key", b"the", b"of", b"and",
             b"stego", b"data", b"channel", b"cipher", b"file"]
    out = b""
    while len(out) < n:
        out += words[rng.integers(0, len(words))] + b" "
    return out[:n]


def load_carrier(path):
    if not path:
        return make_synthetic_audio()
    from scipy.io import wavfile
    _, data = wavfile.read(str(path))
    if data.dtype != np.int16 or data.ndim != 1:
        sys.exit("The carrier must be a 16-bit mono PCM WAV file.")
    return data


def psnr_db(x, y):
    mse = np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(32767.0 ** 2 / mse)


def snr_db(x, y):
    x, y = x.astype(np.float64), y.astype(np.float64)
    den = np.sum((x - y) ** 2)
    return float("inf") if den == 0 else 10 * np.log10(np.sum(x ** 2) / den)


def _tm(fn, *a):
    t = time.perf_counter()
    r = fn(*a)
    return r, (time.perf_counter() - t) * 1e3


def _raw_hkdf(ikm):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    return HKDF(algorithm=hashes.SHA256(), length=64, salt=None, info=HKDF_INFO).derive(ikm)


def pipeline_once(clip, payload, scheme, level, backend, rng):
    ss = k = None
    wire, t_kx = 0, 0.0
    if scheme in ("PQC", "HYBRID"):
        (ek, dk), t1 = _tm(backend.keygen, level)
        (ct, ss), t2 = _tm(backend.encaps, ek)
        ss2, t3 = _tm(backend.decaps, dk, ct)
        if bytes(ss) != bytes(ss2):
            raise RuntimeError("key agreement failed inside the benchmark")
        wire += len(ek) + len(ct)
        t_kx += t1 + t2 + t3
    else:
        ct = b"\x00" * 1088                                   # placeholder: QKD has no KEM ciphertext
    if scheme in ("QKD", "HYBRID"):
        (k, st), t4 = _tm(bb84_exchange, B.BB84_QUBITS, B.BB84_QBER, rng)
        if k is None:
            raise RuntimeError("BB84-sim failed (QBER too high)")
        wire += st["classical_bytes"]
        t_kx += t4
    if scheme == "PQC":
        keys, t_kdf = _tm(derive_keys, bytes(ss))
    elif scheme == "HYBRID":
        keys, t_kdf = _tm(derive_keys, bytes(ss), bytes(k))
    else:
        keys, t_kdf = _tm(_raw_hkdf, bytes(k))
    k_perm = bytes(keys[16:32])
    header = Header(level=LEVEL_CODE[level], mode=MODE_PQC if scheme == "PQC" else MODE_HYBRID_QKDSIM,
                    kem_ct=bytes(ct), body_len=body_length(len(payload)))
    hb = header_encode(header)
    if scheme == "QKD":                                       # no ciphertext: prefix + length field only
        hb = hb[:PREFIX_LEN] + hb[-4:]
    body, t_pack = _tm(pack_bytes, payload, keys, header)
    stego, t_emb = _tm(A.embed_all, clip, hb, body, k_perm)

    def extract():
        A.extract_header(stego, len(hb))
        return A.extract_body(stego, k_perm, header_len=len(hb), body_len=len(body))
    rec, t_ext = _tm(extract)
    data, t_unpack = _tm(unpack_bytes, rec, keys, header)
    rb, sb = np.unpackbits(np.frombuffer(rec, np.uint8)), np.unpackbits(np.frombuffer(body, np.uint8))
    ber = float(np.mean(rb[:len(sb)] != sb)) if len(rb) >= len(sb) else 1.0
    t_aes = t_pack + t_unpack
    return dict(payload_bytes=len(payload), embedded_bits=8 * (len(hb) + len(body)),
                capacity_bits=8 * A.capacity(clip), wire_bytes=wire, t_kx_ms=t_kx, t_kdf_ms=t_kdf, t_aes_ms=t_aes,
                t_embed_ms=t_emb, t_extract_ms=t_ext, t_total_ms=t_kx + t_kdf + t_aes + t_emb + t_ext,
                snr_db=snr_db(clip, stego), psnr_db=psnr_db(clip, stego), ber=ber, ok=bool(data == payload))


def run_scheme(scheme, level, backend_name, carrier, trials, payload_kb, warmups=3, seed=2026):
    """All payload sizes for one scheme, in THIS process. -> (rows, raw)."""
    backend = select_backend(backend_name, level) if scheme != "QKD" else None
    clip = load_carrier(carrier)
    rng = np.random.default_rng(seed)
    kind0, base = B.mem_snapshot()                            # idle baseline, imports and carrier loaded
    rows, raw = [], []
    for kb in payload_kb:
        payload = make_payload(kb * 1024)
        if len(payload) + 1200 > A.capacity(clip):
            print(f"  skip {kb} KiB: exceeds the carrier capacity", file=sys.stderr)
            continue
        for _ in range(warmups):
            pipeline_once(clip, payload, scheme, level, backend, rng)
        trial_rows = []
        for i in range(trials):
            r = pipeline_once(clip, payload, scheme, level, backend, rng)
            trial_rows.append(r)
            raw.append(dict(r, scheme=label(scheme, level), trial=i + 1))
        kind1, peak = B.mem_snapshot()
        tracemalloc_mib = B.tracemalloc_peak_kib(lambda: pipeline_once(clip, payload, scheme, level, backend, rng)) / 1024.0
        agg = {}
        for key in ("t_kx_ms", "t_kdf_ms", "t_aes_ms", "t_embed_ms", "t_extract_ms", "t_total_ms",
                    "snr_db", "psnr_db", "ber", "wire_bytes"):
            agg[key] = statistics.fmean(r[key] for r in trial_rows)
        wire = agg["wire_bytes"]
        rows.append(dict(
            scheme=label(scheme, level), backend=backend.name if backend else "simulation",
            payload_bytes=trial_rows[0]["payload_bytes"], embedded_bits=trial_rows[0]["embedded_bits"],
            capacity_bits=trial_rows[0]["capacity_bits"],
            util_pct=100.0 * trial_rows[0]["embedded_bits"] / trial_rows[0]["capacity_bits"],
            wire_bytes=wire, t_kx_ms=agg["t_kx_ms"], t_kdf_ms=agg["t_kdf_ms"], t_aes_ms=agg["t_aes_ms"],
            t_embed_ms=agg["t_embed_ms"], t_extract_ms=agg["t_extract_ms"], t_total_ms=agg["t_total_ms"],
            t_total_std_ms=B.mean_std([r["t_total_ms"] for r in trial_rows])[1],
            snr_db=agg["snr_db"], psnr_db=agg["psnr_db"], ber=agg["ber"],
            ok=all(r["ok"] for r in trial_rows), pipeline_peak_mib=tracemalloc_mib,
            rho=agg["t_kx_ms"] / agg["t_total_ms"], wire_pct_payload=100.0 * wire / trial_rows[0]["payload_bytes"],
            wire_pct_16kib=100.0 * wire / KIB16,
            proc_baseline_mib=round(base, 2), proc_peak_mib=round(peak, 2),
            proc_delta_mib=round(max(0.0, peak - base), 2) if kind1 == "peak_wset" else None,
            proc_mem_kind=kind1, mem_mode="isolated", trials=trials))
    return rows, raw


def child(args):
    rows, raw = run_scheme(args.scheme, args.level, args.backend, args.carrier, args.trials,
                           [int(x) for x in args.payload_kb.split(",")])
    B.validate_no_secrets(rows)
    print("ROWS:" + json.dumps({"rows": rows, "raw": raw}))


def run_child(scheme, level, args, trials):
    cmd = [sys.executable, str(Path(__file__).resolve()), "--child", "--scheme", scheme, "--level", str(level),
           "--backend", args.backend, "--trials", str(trials), "--payload-kb", args.payload_kb]
    if args.carrier:
        cmd += ["--carrier", args.carrier]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    for line in r.stdout.splitlines():
        if line.startswith("ROWS:"):
            return json.loads(line[5:])
    raise RuntimeError(f"{scheme}-{level} failed: {(r.stderr or r.stdout).strip()[-500:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--machine", default=None)
    ap.add_argument("--backend", default="auto", help="auto (liboqs first), liboqs, openssl or pure-python")
    ap.add_argument("--carrier", default=None, help="16-bit mono WAV; default: 20 s synthetic signal")
    ap.add_argument("--payload-kb", default=",".join(map(str, PAYLOAD_KB)))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--scheme")
    ap.add_argument("--level", type=int, default=768)
    args = ap.parse_args()
    if args.child:
        return child(args)
    trials = 3 if args.dry_run else args.trials
    if not args.dry_run and trials < 10:
        sys.exit("A real E2 run needs at least 10 trials (30 recommended; use --dry-run for fewer).")
    print(f"E2 end-to-end pipeline {'(DRY RUN)' if args.dry_run else ''}  {datetime.now():%Y-%m-%d %H:%M:%S}")
    warns = B.preflight()
    for w in warns:
        print(f"PRE-FLIGHT WARNING: {w}")
    if warns and not args.dry_run and not args.force:
        sys.exit("Fix the warnings (or use --force) before a real run. This is not a quiet timing machine.")
    meta = B.collect_meta(args.backend, args.dry_run)
    meta.update(carrier=args.carrier or "synthetic 20 s", payload_kb=[int(x) for x in args.payload_kb.split(",")],
                pipe_trials=trials, qkd_qubits=B.BB84_QUBITS, qber=B.BB84_QBER,
                notes="Real layers: key layer + container v1 (CBC + HMAC) + audio layer. QKD row embeds an 11-byte "
                      "header (no KEM ciphertext). Hybrid = ML-KEM-768 + BB84-sim benchmark scheme. "
                      "rho = t_kx / t_total; wire_pct_16kib = wire bytes / 16 KiB.")
    pipeline, raw = [], []
    for scheme, level in SCHEMES:
        res = run_child(scheme, level, args, trials)
        pipeline += res["rows"]
        raw += res["raw"]
        for r in res["rows"]:
            print(f"  {r['payload_bytes'] // 1024:>3} KiB  {r['scheme']:<34} total {r['t_total_ms']:8.1f} ms  "
                  f"rho {r['rho']:.3f}  wire {r['wire_bytes']:.0f} B  PSNR {r['psnr_db']:.1f} dB  ok={r['ok']}")
    folder = ROOT / "results" / "vaibhav" / ("dry_run" if args.dry_run else "")
    path = B.write_json(folder / f"e2_{B.machine_label(args.machine)}_{datetime.now():%Y%m%d}.json",
                        {"meta": meta, "pipeline": pipeline, "pipeline_raw": raw})
    print(f"\nSaved {path}")


if __name__ == "__main__":
    main()

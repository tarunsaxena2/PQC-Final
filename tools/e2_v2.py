"""E2 on container v3 (Week 6, G-02): time each stage of signed hide and verified extract, in memory.

    python tools/e2_v2.py                     30 trials, synthetic 60 s carrier -> results/e2_v2/
    python tools/e2_v2.py --trials 2 --quick  smoke run

Not timed: key generation and unlocking the SIGNING key (once per scheme).
receiver_key_ms includes the passphrase KDF that unlocks the receiver's secret key, as in real use.
The old E2 (container v1) stays in pqc_stego_benchmark.py; do not mix the two sets of numbers.
"""
import argparse
import csv
import os
import platform
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import facade_cv2 as F                  # noqa: E402
import container_v2_glue as G           # noqa: E402
import container_v3 as C2               # noqa: E402  (the tool writes container v3)
import container_v3_glue as G3          # noqa: E402
from key_layer.dk_storage import read_ek  # noqa: E402
from key_layer.interface import write_qkd_keyfile  # noqa: E402
from pqc_stego_benchmark import make_payload, make_synthetic_audio, psnr_db  # noqa: E402

PW = "e2-benchmark-passphrase"          # throwaway keys in a temporary folder
SCHEMES = [("PQC-768", 768, "pqc"), ("PQC-1024", 1024, "pqc"),
           ("HYBRID-X25519", 768, "hybrid-x25519"), ("HYBRID-QKDSIM", 768, "hybrid-qkdsim")]
STAGES = ("seal_ms", "sign_ms", "embed_ms", "header_ms", "receiver_key_ms", "open_ms", "verify_ms")


def timed(fn, *a, **k):
    t = time.perf_counter()
    r = fn(*a, **k)
    return r, (time.perf_counter() - t) * 1000.0


def one_trial(clip, payload, level, mode, ek, dk, qkd, signer, verifier, backend, measure_psnr=True):
    skey = bytes(range(32))                              # fixed benchmark stego key (audio layer v3)
    _, ek_bytes = read_ek(ek)
    clevel = F.LEVEL_OF[level]
    t = {}

    def sign(message):
        sig, t["sign_ms"] = timed(signer.sign, message)
        return sig

    def verify(message, sig):
        ok, t["verify_ms"] = timed(verifier.verify, message, sig)
        return ok

    (wire, sealed, k_perm), total_seal = timed(G3.seal, payload, ek_bytes, ek, qkd, mode, sign,
                                             stego_key=skey, backend=backend)
    t["seal_ms"] = total_seal - t["sign_ms"]              # KEM encapsulation + key derivation + AES-GCM
    stego, t["embed_ms"] = timed(F.AudioAdapter.embed, clip, wire, sealed, k_perm, ek_bytes, stego_key=skey)
    n = C2.blob_len(clevel)

    def header():
        raw = F.AudioAdapter.read_blob(stego, n, ek_bytes, stego_key=skey)
        return C2.read_blob(raw, ek_bytes, clevel, F.A.capacity(stego) - n, C2.derive_mask_seed(skey, ek_bytes))

    blob, t["header_ms"] = timed(header)
    (cands, keys), t["receiver_key_ms"] = timed(G.receiver_candidates, blob, dk, PW, qkd, backend)
    try:
        opened, t["open_ms"] = timed(C2.open_with_candidates, blob, cands,
                                     F.AudioAdapter.read_sealed(stego, n, ek_bytes, stego_key=skey))
        result = C2.finalize(opened, blob, ek_bytes, verify=verify, require_signature=True)
    finally:
        for k in keys.values():
            k.zeroise()
    t["total_ms"] = sum(t[s] for s in STAGES)
    stored = len(wire) + len(sealed)
    return dict(t, ok=result.verified and result.payload == payload, stored_bytes=stored,
                overhead_bytes=stored - len(payload), psnr_db=psnr_db(clip, stego) if measure_psnr else None)


def traced_peak_mib(args):
    """Peak memory traced by Python (incl. NumPy arrays) during one signed hide + verified extract.

    A separate, untimed trial: tracing slows the code. Memory that liboqs allocates in C is not counted, and the
    carrier, already loaded before tracing starts, is not included. Not a process (RSS) figure.
    """
    tracemalloc.start()
    try:
        one_trial(*args, measure_psnr=False)
        return tracemalloc.get_traced_memory()[1] / 2 ** 20
    finally:
        tracemalloc.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description="E2 on container v3")
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--seconds", type=int, default=60, help="length of the synthetic carrier")
    ap.add_argument("--payload-kb", default="1,2,4,8")
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--out", default=str(ROOT / "results" / "e2_v2"))
    ap.add_argument("--quick", action="store_true", help="1 KB only")
    a = ap.parse_args(argv)
    kbs = [1] if a.quick else [int(x) for x in a.payload_kb.split(",")]
    backend = F.F.normalize_backend(a.backend)
    clip = make_synthetic_audio(a.seconds)
    raw_rows, summary = [], []

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        info = F.sign_keygen_info(td, PW, "sender")
        F.pin_add(td / "pins.json", "sender", info["vk_path"], info["fingerprint"])
        signer = F.Signer.from_file(info["sk_path"], PW)
        verifier = F.PinnedVerifier(F.PinStore(td / "pins.json"), "sender")
        qkd_file = write_qkd_keyfile(td / "qkd.key")
        try:
            for name, level, mode in SCHEMES:
                ek, dk = F.keygen(level, td / name, PW, backend=backend, hybrid=mode == "hybrid-x25519")
                qkd = qkd_file if mode == "hybrid-qkdsim" else None
                for kb in kbs:
                    payload = make_payload(kb * 1024)
                    args = (clip, payload, level, mode, ek, dk, qkd, signer, verifier, backend)
                    try:
                        F.AudioAdapter.check_fits(clip, C2.blob_len(F.LEVEL_OF[level]),
                                                  C2.sealed_len_for(F.signature_size(), len(payload)),
                                                  stego_key=bytes(32))
                    except (F.V2.LowPayloadPolicyError, F.A.PayloadTooLargeError):
                        print("skip %s %d KB: over the payload limit for a %d s carrier" % (name, kb, a.seconds))
                        continue
                    one_trial(*args)                       # warm-up
                    rows = [one_trial(*args) for _ in range(a.trials)]
                    for i, r in enumerate(rows, 1):
                        raw_rows.append(dict(scheme=name, payload_bytes=len(payload), trial=i, **r))
                    peak = round(traced_peak_mib(args), 2)
                    med = {k: round(statistics.median(r[k] for r in rows), 3)
                           for k in STAGES + ("total_ms", "psnr_db")}
                    summary.append(dict(scheme=name, payload_bytes=len(payload), trials=a.trials,
                                        overhead_bytes=rows[0]["overhead_bytes"], ok=all(r["ok"] for r in rows), **med, traced_peak_mib=peak))
                    print("%-14s %2d KB  total %8.1f ms  PSNR %.1f dB  mem %6.1f MiB  ok=%s"
                          % (name, kb, med["total_ms"], med["psnr_db"], peak, summary[-1]["ok"]))
        finally:
            signer.zeroise()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = dict(python=platform.python_version(), os=platform.platform(), cpu=platform.processor(),
                cores=os.cpu_count(), carrier="synthetic %d s" % a.seconds, backend=F.backend_banner(backend))
    for fname, rows in (("e2_v2_median.csv", summary), ("e2_v2_raw.csv", raw_rows),
                        ("e2_v2_meta.csv", [meta])):
        if not rows:
            print("nothing fitted the carrier; no results written")
            return 1
        with open(out / fname, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("written to %s" % out)
    return 0 if all(r["ok"] for r in summary) else 1


if __name__ == "__main__":
    sys.exit(main())

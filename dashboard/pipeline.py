"""Runs the PROJECT's own hide / extract (code/facade_real.py) and measures it. No other embedding or
encryption code is used here: the stage timers only wrap the functions the facade already calls.
"""
import hashlib
import json
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "code", ROOT / "dashboard"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import container_crypto  # noqa: E402
import facade_real as F  # noqa: E402
import metrics as M  # noqa: E402
from container_header import Header, header_encode  # noqa: E402
from key_layer import derive_keys, write_qkd_keyfile  # noqa: E402
from key_layer.bb84_sim import bb84_exchange, bb84_session  # noqa: E402

A = F.A
_LOCK = threading.RLock()          # the timers patch module attributes, so one run at a time


@contextmanager
def _stages(targets, times, seen):
    """targets: (object, attribute, stage name). Records time (ms) and the arguments / result."""
    saved = []

    def wrap(fn, name):
        def inner(*a, **k):
            # copies, because the facade wipes its bytearrays when it finishes
            snap = tuple(bytes(x) if isinstance(x, bytearray) else x for x in a)
            t0 = time.perf_counter()
            out = fn(*a, **k)
            times[name] = times.get(name, 0.0) + (time.perf_counter() - t0) * 1000
            first = out[0] if isinstance(out, tuple) and out else out
            seen[name] = (snap, k, out, bytes(first) if isinstance(first, (bytes, bytearray)) else first)
            return out
        return inner

    with _LOCK:
        try:
            for obj, attr, name in targets:
                fn = getattr(obj, attr)
                saved.append((obj, attr, fn))
                setattr(obj, attr, wrap(fn, name))
            yield
        finally:
            for obj, attr, fn in saved:
                setattr(obj, attr, fn)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprint(data):
    """First 16 hex digits of SHA-256. Lets two keys be compared without ever showing them."""
    return hashlib.sha256(bytes(data)).hexdigest()[:16]


def dk_file_info(path):
    """Public parameters stored in the clear at the start of receiver.dk.enc."""
    raw = Path(path).read_bytes()
    if len(raw) < 27 or raw[:4] != b"PQDK":
        return None
    return {"bytes": len(raw), "salt": raw[8:24].hex(), "scrypt_n": 1 << raw[24], "r": raw[25], "p": raw[26]}


def key_block(keys):
    """Fingerprints of the three keys cut from the 64-byte HKDF output."""
    return [("K_AES", "bytes 0-15", 16, "encrypts the message", fingerprint(keys[:16])),
            ("K_perm", "bytes 16-31", 16, "chooses the hidden positions in the audio", fingerprint(keys[16:32])),
            ("K_MAC", "bytes 32-63", 32, "authentication tag (CBC mode)", fingerprint(keys[32:64]))]


def read_wav(path):
    rate, data = wavfile.read(path if hasattr(path, "read") else str(path))
    return rate, data


def run_hide(carrier, message, workdir, passphrase, level=768, mode="pqc", gcm=False, backend="auto",
             bb84_qber=0.02):
    """Keys, hide. Returns everything needed for extract() and the metrics."""
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    msg = message.encode("utf-8") if isinstance(message, str) else bytes(message)
    if not msg:
        raise F.FacadeError("type a message to hide")
    (work / "message.txt").write_bytes(msg)
    times, seen = {}, {}
    qkd_file = None
    qkd_info = None
    if mode == "hybrid-qkdsim":
        t0 = time.perf_counter()
        key, st = bb84_exchange(qber=bb84_qber)
        times["BB84 simulation (K_QKD)"] = (time.perf_counter() - t0) * 1000
        if key is None:
            raise F.FacadeError("the BB84 simulation produced no key at this channel error rate; lower it")
        qkd_file = write_qkd_keyfile(work / "qkd_sim.key", key)
        qkd_info = {"qber_est": st["qber_est"], "sessions": st["sessions"], "classical_bytes": st["classical_bytes"]}

    t0 = time.perf_counter()
    for old in work.glob("receiver_*"):
        old.unlink()
    ek, dk = F.keygen(level, work, passphrase, backend=backend, hybrid=(mode == "hybrid-x25519"))
    times["Key generation (+ scrypt key file)"] = (time.perf_counter() - t0) * 1000

    stego_path = work / "stego.wav"
    targets = [(F, "encapsulate_to_file_key", "KEM encapsulation"),
               (F, "derive_for_mode", "Key derivation (HKDF)"),
               (F, "pack_bytes", "Encrypt + authenticate"),
               (A, "embed_header", "Embed header (DCT + QIM)"),
               (A, "embed_body", "Embed body (permute + DCT + QIM)")]
    t0 = time.perf_counter()
    with _stages(targets, times, seen):
        F.hide(carrier, work / "message.txt", ek, level, mode, qkd_key_file=qkd_file, out=stego_path,
               backend=backend, gcm=gcm)
    total = (time.perf_counter() - t0) * 1000
    times["Read, checks and write WAV"] = max(0.0, total - sum(times.get(t[2], 0.0) for t in targets))

    keys = bytes(seen["Key derivation (HKDF)"][2])   # copy taken before the facade wipes it
    body = bytes(seen["Encrypt + authenticate"][2])
    ct = seen["KEM encapsulation"][2][0]
    header = header_encode(seen["Encrypt + authenticate"][0][2])
    ss = seen["Key derivation (HKDF)"][0][1]
    ek_bytes, dk_bytes = Path(ek).read_bytes(), Path(dk).read_bytes()
    trace = {"ek_bytes": len(ek_bytes), "ek_fp": fingerprint(ek_bytes), "ek_preview": ek_bytes[-32:].hex(),
             "dk_info": dk_file_info(dk), "dk_fp": fingerprint(dk_bytes), "ct_len": len(ct),
             "ct_fp": fingerprint(ct), "ct_preview": bytes(ct[:32]).hex(), "ss_fp": fingerprint(ss),
             "ss_len": len(ss), "keys": key_block(keys),
             "qkd_fp": fingerprint(Path(qkd_file).read_bytes()) if qkd_file else None}
    return {"carrier": Path(carrier), "stego": stego_path, "dk": Path(dk), "ek": Path(ek), "qkd_file": qkd_file,
            "qkd_info": qkd_info, "message": msg, "level": level, "mode": mode, "gcm": gcm, "backend": backend,
            "times_hide": times, "header": header, "body": body, "kem_ct_len": len(ct),
            "_keys_for_analysis": keys, "stego_sha": sha256(stego_path),
            "backend_banner": F.backend_banner(backend), "trace": trace}


def decrypt(stego, dk, passphrase, qkd_file=None, backend="auto"):
    """Decrypt any stego WAV made by this project with extract(). Needs the receiver's key file.

    On failure the exception carries .trace with the steps that were reached."""
    stego, dk = Path(stego), Path(dk)
    out = stego.with_name("extracted.bin")
    if out.exists():
        out.unlink()
    times, seen, trace = {}, {}, {}
    targets = [(F, "decapsulate_from_file", "Open key file (scrypt) + decapsulate"),
               (F, "derive_for_mode", "Key derivation (HKDF)"),
               (A, "extract_body", "Extract body (DCT + permute + QIM)"),
               (F, "unpack_bytes", "Verify MAC + decrypt")]
    try:
        _, clip = read_wav(stego)
        header, hlen = F._stego_header(clip)
        trace["header"] = {"level": F.HEADER_TO_LEVEL[header.level], "mode": F.HEADER_MODE_NAMES[header.mode],
                           "cipher": "AES-GCM" if header.gcm else "AES-CBC + HMAC", "header_bytes": hlen,
                           "body_bytes": header.body_len, "ct_len": len(header.kem_ct),
                           "ct_fp": fingerprint(header.kem_ct)}
    except Exception:
        pass                              # extract() below reports the problem in its own words
    before = sha256(stego)
    t0 = time.perf_counter()
    try:
        with _stages(targets, times, seen):
            F.extract(stego, dk, passphrase, qkd_key_file=qkd_file, out=out, backend=backend)
    except Exception as exc:
        exc.trace = _receiver_trace(trace, seen)
        raise
    total = (time.perf_counter() - t0) * 1000
    times["Read, header parse and write"] = max(0.0, total - sum(times.values()))
    return {"data": out.read_bytes(), "times_extract": times, "stego_sha_before": before,
            "stego_after": stego.read_bytes(),          # the file as the extraction step leaves it (read again from disk)
            "total_ms": total,
            "_keys_for_analysis": bytes(seen["Key derivation (HKDF)"][3]),
            "stego_sha_after": sha256(stego), "trace": _receiver_trace(trace, seen)}


def _receiver_trace(trace, seen):
    if "Open key file (scrypt) + decapsulate" in seen:
        trace["ss_fp"] = fingerprint(seen["Open key file (scrypt) + decapsulate"][3])
    if "Key derivation (HKDF)" in seen:
        trace["keys"] = key_block(seen["Key derivation (HKDF)"][3])
    trace["mac_checked"] = "Extract body (DCT + permute + QIM)" in seen
    return trace


def embedded_bit_errors(stego, keys, header, body):
    """BER of what the sender embedded (header + body) against what is read back from the stego file."""
    _, samples = read_wav(stego)
    got_h = A.extract_header(samples, len(header))
    got_b = A.extract_body(samples, keys[16:32], header_len=len(header), body_len=len(body))
    return M.bit_errors(header + body, got_h + got_b)


# What this running app has hidden, by stego SHA-256, so the receiver's page finds it even after a page refresh.
# Kept in memory only, and gone when the app is stopped.
HIDES = {}


def remember(run):
    HIDES[run["stego_sha"]] = {"record": json.loads(hide_record(run)), "cover": run["cover_bytes"],
                               "message": run["message"]}
    while len(HIDES) > 10:
        HIDES.pop(next(iter(HIDES)))


def hide_record(run):
    """What the receiver's page needs for BER and hide timings. Only public data: the embedded header and
    ciphertext are in the stego file anyway, and no key or plaintext is included."""
    return json.dumps({"stego_sha256": run["stego_sha"], "header_hex": run["header"].hex(), "file_name": run.get("file_name"), "body_hex": run["body"].hex(),
                       "times_hide": run["times_hide"], "sender_trace": run["trace"]}, indent=1)


class _FixedRandom:
    """Stands in for the os module inside container_crypto so both runs get the same IV / nonce."""
    @staticmethod
    def urandom(n):
        return bytes(range(n))


def _body_with_fixed_iv(message, keys, gcm):
    hdr = Header(level=2, mode=0, kem_ct=bytes(1088), body_len=container_crypto.body_length(len(message), gcm),
                 gcm=gcm)
    with _LOCK:
        real = container_crypto.os
        container_crypto.os = _FixedRandom
        try:
            body = container_crypto.pack_bytes(message, keys, hdr)
        finally:
            container_crypto.os = real
    iv = 12 if gcm else 16
    tag = 16 if gcm else 32
    return body[iv:-tag], body[-tag:]


def avalanche(run, trials=64, seed=1):
    """Flip ONE input bit, measure the percentage of output bits that change. Uses the project's
    pack_bytes() and derive_keys() with the IV / nonce held fixed so only the flipped bit differs."""
    rng = np.random.default_rng(seed)
    keys, msg, gcm = run["_keys_for_analysis"], run["message"], run["gcm"]
    base_ct, base_tag = _body_with_fixed_iv(msg, keys, gcm)
    res = {"Message bit -> ciphertext": [], "Message bit -> MAC tag": [], "AES key bit -> ciphertext": [],
           "Shared-secret bit -> derived 64 B key block": [], "Permutation key bit -> embedding positions": []}
    ss = rng.bytes(32)
    n_pos = (read_wav(run["carrier"])[1].size // A.FRAME) * A.BAND
    base_perm = A.perm_from_key(keys[16:32], n_pos)
    base_okm = derive_keys(ss)
    for _ in range(trials):
        ct, tag = _body_with_fixed_iv(M.flip_bit(msg, int(rng.integers(len(msg) * 8))), keys, gcm)
        res["Message bit -> ciphertext"].append(M.bit_change_percent(base_ct, ct))
        res["Message bit -> MAC tag"].append(M.bit_change_percent(base_tag, tag))
        k2 = M.flip_bit(keys[:16], int(rng.integers(128))) + keys[16:]
        res["AES key bit -> ciphertext"].append(M.bit_change_percent(base_ct, _body_with_fixed_iv(msg, k2, gcm)[0]))
        okm = derive_keys(M.flip_bit(ss, int(rng.integers(256))))
        res["Shared-secret bit -> derived 64 B key block"].append(M.bit_change_percent(base_okm, okm))
        p = A.perm_from_key(M.flip_bit(keys[16:32], int(rng.integers(128))), n_pos)
        res["Permutation key bit -> embedding positions"].append(100.0 * float(np.mean(p != base_perm)))
    return [{"test": k, "mean_percent": float(np.mean(v)), "sd": float(np.std(v)), "trials": trials}
            for k, v in res.items()]


def measure_qber(channel_error, eve=False, sessions=30, n=2048, seed=None):
    """QBER of the project's BB84 SIMULATION (not part of the audio, not quantum security)."""
    rng = np.random.default_rng(seed)
    t0 = time.perf_counter()
    stats = [bb84_session(n, channel_error, rng, eve=eve) for _ in range(sessions)]
    q = np.array([s["qber_est"] for s in stats])
    return {"qber_mean": float(q.mean()), "qber_sd": float(q.std()), "sessions": sessions, "qubits_each": n,
            "aborted": int(sum(s["aborted"] for s in stats)), "keys_ok": int(sum(s["ok"] for s in stats)),
            "time_ms": (time.perf_counter() - t0) * 1000, "values": q.tolist()}

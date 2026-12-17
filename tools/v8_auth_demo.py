"""Sender-authentication demo for the panel and for section 6.12a (Week 5).

    python tools/v8_auth_demo.py
Uses real container headers (code/container_header.py), real ML-DSA through liboqs and the pin store.
Writes notes/vaibhav/week5/auth_demo_log.md. Prints sizes and True / False only, never keys.
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import container_header as H  # noqa: E402
from key_layer import sender_auth as A  # noqa: E402
from key_layer.selector import select_backend  # noqa: E402

PW = "demo passphrase 123"


def main():
    if not A.available():
        sys.exit("ML-DSA-65 is not enabled in this liboqs build: sender authentication cannot be demonstrated.")
    b = select_backend("auto", 768)
    ek, _ = b.keygen(768)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        alice = A.generate_sender_keys(d / "alice", PW, log2n=12)
        mallory = A.generate_sender_keys(d / "mallory", PW, log2n=12)
        store = A.PinStore(d / "pins.json")
        steps = []
        wrong_fp = "0000-0000-0000-0000-0000-0000-0000-0000"
        try:
            store.add("alice", alice["vk_path"], wrong_fp); r = "pinned (BAD)"
        except A.SenderAuthError as e:
            r = f"refused: {e}"
        steps.append(("Receiver tries to pin Alice's key with a wrong fingerprint", r))
        store.add("alice", alice["vk_path"], alice["fingerprint"])
        steps.append(("Receiver pins Alice's key after comparing the fingerprint over a trusted channel", f"pinned, fingerprint {alice['fingerprint']}"))

        hdr = H.Header(level=2, mode=H.MODE_HYBRID_X25519, kem_ct=os.urandom(H.ct_len(2, H.MODE_HYBRID_X25519)), body_len=100, gcm=True)
        header, nonce = H.header_encode(hdr), os.urandom(12)
        alg, sk = A.load_signing_key(alice["sk_path"], PW)
        sig = A.sign_container(bytes(sk), alg, header, nonce, ek)
        steps.append(("Alice signs the container header + nonce + receiver key hash", f"{alg}, signature {len(sig)} B, signed message {len(A.signed_message(alg, header, nonce, ek))} B"))

        def check(label, h=header, n=nonce, e=ek, s=sig, name="alice"):
            try:
                A.verify_pinned(store, name, h, n, e, s); steps.append((label, "accepted"))
            except A.SenderAuthError as exc:
                steps.append((label, f"rejected: {exc}"))
        check("Receiver verifies the genuine file against the pinned key")
        bad = bytearray(header); bad[1] ^= 0x01
        check("One bit of the header (mode / level area) is changed", h=bytes(bad))
        check("One bit of the nonce is changed", n=bytes([nonce[0] ^ 1]) + nonce[1:])
        check("The file is passed off as made for another receiver", e=os.urandom(len(ek)))
        s2 = bytearray(sig); s2[100] ^= 1
        check("One bit of the signature is changed", s=bytes(s2))
        _, msk = A.load_signing_key(mallory["sk_path"], PW)
        forged = A.sign_container(bytes(msk), "ML-DSA-65", header, nonce, ek)
        check("Mallory signs the same header with her own key", s=forged)
        try:
            store.check_key_file("alice", mallory["vk_path"]); r = "accepted (BAD)"
        except A.SenderAuthError as e:
            r = f"rejected: {e}"
        steps.append(("Mallory hands over her verification key file as 'Alice's'", r))
        check("Signature checked under a name that was never pinned", name="bob")

    expect = ["refused", "pinned", "ML-DSA", "accepted"] + ["rejected"] * 7
    ok = all(s[1].startswith(e) or e in s[1][:10] for s, e in zip(steps, expect))
    lines = ["# Sender-authentication demo log (Week 5, V8-2)", "", f"ML-KEM back-end: {b.label}", "",
             "| Step | Result |", "|---|---|", *[f"| {a} | {r} |" for a, r in steps], "",
             f"Mallory's verification-key fingerprint: {mallory['fingerprint']}", "",
             "Expected: only the genuine file is accepted; every changed, forged or unpinned case is rejected.",
             "The fingerprint comparison over a trusted channel is what stops an attacker who replaces both the key and the file."]
    text = "\n".join(lines) + "\n"
    out = ROOT / "notes" / "vaibhav" / "week5" / "auth_demo_log.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    print("DEMO " + ("PASSED" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

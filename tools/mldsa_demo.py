"""ML-DSA demo (Week 3 Day 3, V7): sign the receiver's ek, verify it, show a substituted ek rejected.

    python tools/mldsa_demo.py
Writes notes/vaibhav/week3/mldsa_demo_log.md. Prints sizes and True / False only, never keys.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from key_layer import signing as S  # noqa: E402
from key_layer.selector import select_backend  # noqa: E402


def main():
    if not S.available():
        sys.exit("ML-DSA-65 is not enabled in this liboqs build: this stays a design note (see the plan).")
    b = select_backend("auto", 768)
    ek, _ = b.keygen(768)
    atk_ek, _ = b.keygen(768)
    vk, sk = S.generate_signing_keys()
    sig = S.sign_ek(sk, ek, 768)
    avk, ask = S.generate_signing_keys()
    forged = S.sign_ek(ask, atk_ek, 768)
    steps = [
        ("Receiver signs its ML-KEM-768 public key with ML-DSA-65", f"verification key {len(vk)} B, signature {len(sig)} B"),
        ("Sender verifies the genuine ek with the receiver's verification key", S.verify_ek(vk, ek, 768, sig)),
        ("Attacker swaps in his own ek, keeps the receiver's signature", S.verify_ek(vk, atk_ek, 768, sig)),
        ("Attacker signs his own ek with his own key; sender still trusts the receiver's key", S.verify_ek(vk, atk_ek, 768, forged)),
        ("Same forgery checked with the attacker's key (shows why the fingerprint must be compared)", S.verify_ek(avk, atk_ek, 768, forged)),
        ("Genuine signature checked for ML-KEM-1024 (level is bound into the message)", S.verify_ek(vk, ek, 1024, sig)),
    ]
    lines = ["# ML-DSA demo log (Week 3 Day 3)", "", f"ML-KEM back-end: {b.label}", "",
             "| Step | Result |", "|---|---|", *[f"| {a} | {r} |" for a, r in steps], "",
             f"Receiver verification-key fingerprint: {S.fingerprint(vk)}",
             f"Attacker verification-key fingerprint: {S.fingerprint(avk)}", "",
             "Expected: step 2 True; steps 3, 4 and 6 False; step 5 True. The sender must get the receiver's",
             "fingerprint over a trusted channel; otherwise an attacker can substitute both keys."]
    text = "\n".join(lines) + "\n"
    out = ROOT / "notes" / "vaibhav" / "week3" / "mldsa_demo_log.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    ok = (steps[1][1] is True and steps[2][1] is False and steps[3][1] is False and steps[4][1] is True and steps[5][1] is False)
    print("DEMO " + ("PASSED" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

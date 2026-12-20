r"""tool_cli_v2.py - command-line tool v2 (Week 5, D1/D2). Superset of tool_cli_real.py.

    python code\tool_cli_v2.py [--mock] backends | keygen | sign-keygen | hide | extract | capacity | qkd-keyfile | selftest
New in v2:
    sign-keygen --out DIR                         sender signing key pair (ML-DSA-65): sender_sign.vk (public) + .sk (secret)
    hide    --ct-file CT.bin                      write the KEM ciphertext to a separate file (not carried in the audio)
    hide    --sign SENDER.sk [--sig-out F.sig]    sign the embedded bytes (signature file; default <stego>.sig)
    extract --ct-file CT.bin                      read the ciphertext from the separate file
    extract --verify SENDER.vk [--sig-file F.sig] check the sender signature BEFORE decrypting; no output if it fails
    --container v2                                use container v2 (signature inside, no magic); extract needs --ek;
                                                  sign-keygen --name, pin-add, extract --verify --pin-store --sender
    --mock                                        run on facade_v2_mock (no crypto) - for D2 flow tests only
Passphrases: hidden prompt, or env PQC_STEGO_PASSPHRASE (key) / PQC_STEGO_SIGN_PASSPHRASE (signing key).
Exit codes: 0 ok | 1 cancelled | 2 other error / usage | 3 bad signature | 4 wrong key, passphrase or authentication
            | 5 missing or bad side file (--ct-file, signature, QKD key) | 6 bad stego file, carrier or unsupported audio
            | 7 payload too large
"""
import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import facade_v2 as R  # noqa: E402  (errors, exit codes, real facade)

ENV_PASSPHRASE, ENV_SIGN = "PQC_STEGO_PASSPHRASE", "PQC_STEGO_SIGN_PASSPHRASE"
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")
F = R   # the active facade (R or the mock); set in main()


def _ask(env, prompt, confirm=False):
    v = os.environ.get(env)
    if v:
        return v
    try:
        p = getpass.getpass(prompt)
        if confirm and getpass.getpass("Repeat passphrase: ") != p:
            raise R.FacadeError("The two passphrases differ.")
        return p
    except (KeyboardInterrupt, EOFError):
        print("Cancelled.")
        sys.exit(1)


def ask_passphrase(confirm=False):
    return _ask(ENV_PASSPHRASE, "Passphrase (at least 8 characters): ", confirm)


def ask_sign_passphrase(confirm=False):
    return _ask(ENV_SIGN, "Signing-key passphrase (at least 8 characters): ", confirm)


def need_file(path, what):
    if not Path(path).is_file():
        raise R.FacadeError("%s not found: %s" % (what, path))


def cmd_backends(a):
    for name in ("liboqs", "openssl", "pure-python"):
        try:
            print("  %-12s available   %s" % (name, R.backend_banner(name)))
        except R.FacadeError:
            print("  %-12s NOT available" % name)
    print(F.backend_banner("auto"))


def cmd_keygen(a):
    hybrid = a.hybrid
    if a.container == "v2" and not a.plain and a.level == 768:
        hybrid = True       # Week 5: the default key pair is X25519 + ML-KEM-768 (key layer default_mode)
    ek, dk = F.keygen(a.level, a.out, ask_passphrase(True), backend=a.backend, hybrid=hybrid)
    print(F.backend_banner(a.backend))
    print("Public key (share with the sender):   %s" % ek)
    print("Secret key (keep private, encrypted): %s" % dk)


def cmd_sign_keygen(a):
    if a.container == "v2":
        info = F.sign_keygen_info(a.out, ask_sign_passphrase(True), a.name)
        print("Verification key (give to the receiver): %s" % info["vk_path"])
        print("Signing key (keep private, encrypted):   %s" % info["sk_path"])
        print("Fingerprint: %s" % info["fingerprint"])
        print("Tell the receiver this fingerprint over a trusted channel (voice, in person); they check it in pin-add.")
        return
    vk, sk = F.sign_keygen(a.out, ask_sign_passphrase(True))
    print("Verification key (give to the receiver): %s" % vk)
    print("Signing key (keep private, encrypted):   %s" % sk)


def cmd_pin_add(a):
    if a.container != "v2":
        raise R.FacadeError("pin-add is part of container v2: use  --container v2 pin-add ...")
    fp = F.pin_add(a.store, a.name, a.vk, a.fingerprint, replace=a.replace)
    print("Pinned sender '%s' (fingerprint %s) in %s" % (a.name, fp, a.store))


def _ecc(a):
    """--ecc (Reed-Solomon, container v2 only). Both sides must use it, so the receiver passes --ecc too."""
    if not getattr(a, "ecc", False):
        return {}
    if a.container != "v2" or a.mock:
        raise R.FacadeError("--ecc needs --container v2 (real audio layer v2)")
    return {"ecc": True}


def cmd_hide(a):
    for p, w in ((a.carrier, "carrier"), (a.file, "file to hide"), (a.ek, "public key file")):
        need_file(p, w)
    sp = ask_sign_passphrase() if a.sign else None
    mode = a.mode
    if mode is None:
        mode = "pqc"
        if a.container == "v2":     # follow the key file: a hybrid key pair means hybrid-x25519
            try:
                from key_layer import ek_file_info
                mode = "hybrid-x25519" if ek_file_info(a.ek)[1] else "pqc"
            except Exception:
                mode = "pqc"
    r = F.hide(a.carrier, a.file, a.ek, a.level, mode, qkd_key_file=a.qkd_key_file, out=a.out, backend=a.backend,
               gcm=a.gcm, ct_file=a.ct_file, sign_key=a.sign, sign_passphrase=sp, sig_out=a.sig_out, **_ecc(a))
    print(F.backend_banner(a.backend))
    print("Stego file written: %s" % r.stego)
    if r.ct_file:
        print("Ciphertext file written: %s   (send it to the receiver; the stego file alone cannot be decrypted)" % r.ct_file)
    if r.sig_file:
        print("Signature file written:  %s" % r.sig_file)


def cmd_extract(a):
    need_file(a.stego, "stego file")
    need_file(a.dk, "secret key file")
    if a.container == "v2":
        extra = {"ek": a.ek, "verify": bool(a.verify), "pin_store": a.pin_store, "sender": a.sender}
    else:
        if a.verify is True:
            raise R.FacadeError("--verify needs the sender verification key: --verify SENDER.vk")
        extra = {"verify_key": a.verify, "sig_file": a.sig_file}
    r = F.extract(a.stego, a.dk, ask_passphrase(), qkd_key_file=a.qkd_key_file, out=a.out, backend=a.backend,
                  ct_file=a.ct_file, **extra, **_ecc(a))
    if a.verify:
        print("Sender signature: VALID")
    print("File recovered: %s" % r.out)


def cmd_capacity(a):
    need_file(a.carrier, "carrier")
    print("Total capacity: %d bytes (header + body)" % F.capacity(a.carrier))
    for mode in ("pqc", "hybrid-qkdsim", "hybrid-x25519"):
        for gcm in (False, True):
            print("  largest file, level %d, %-14s %-9s: %d bytes" % (
                a.level, mode, "GCM" if gcm else "CBC+HMAC", F.max_payload_bytes(a.carrier, a.level, mode, gcm)))


def cmd_qkd(a):
    from key_layer import write_qkd_keyfile
    print("Simulated-QKD key file written: %s" % write_qkd_keyfile(a.out))
    print("This is a SIMULATION shared out of band. It is not quantum security.")


def cmd_selftest(a):
    if getattr(sys, "frozen", False):          # inside the .exe: sys.executable is the exe itself, so run in-process
        import selftest_v2
        selftest_v2.main()
        return
    sys.exit(subprocess.run([sys.executable, str(HERE / "selftest_v2.py")]).returncode)


def build_parser():
    ap = argparse.ArgumentParser(description="PQC (ML-KEM) hybrid audio steganography tool v2")
    ap.add_argument("--container", choices=("v1", "v2"), default="v1",
                    help="v1 = container v1 + side-file signature (default); v2 = Uday's container v2 (signature inside)")
    ap.add_argument("--mock", action="store_true", help="use the mock facade (no cryptography; flow tests only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backends").set_defaults(fn=cmd_backends)
    k = sub.add_parser("keygen")
    k.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    k.add_argument("--out", default="keys")
    k.add_argument("--backend", default="auto", choices=BACKENDS)
    k.add_argument("--hybrid", action="store_true")
    k.add_argument("--plain", action="store_true", help="container v2: make a classical ML-KEM key pair (default at 768 is hybrid)")
    k.set_defaults(fn=cmd_keygen)
    s = sub.add_parser("sign-keygen")
    s.add_argument("--out", default="keys")
    s.add_argument("--name", default="sender", help="file base name, container v2 only (alice -> alice.sigvk, alice.sigsk.enc)")
    s.set_defaults(fn=cmd_sign_keygen)
    pn = sub.add_parser("pin-add", help="container v2: pin a sender verification key (receiver side)")
    pn.add_argument("--store", required=True, help="pins.json")
    pn.add_argument("--name", required=True)
    pn.add_argument("--vk", required=True, help="sender .sigvk file")
    pn.add_argument("--fingerprint", required=True, help="fingerprint the sender told you over a trusted channel")
    pn.add_argument("--replace", action="store_true")
    pn.set_defaults(fn=cmd_pin_add)
    h = sub.add_parser("hide")
    h.add_argument("--carrier", required=True)
    h.add_argument("--file", required=True)
    h.add_argument("--ek", required=True)
    h.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    h.add_argument("--mode", default=None, choices=("pqc", "hybrid-x25519", "hybrid-qkdsim"),
                   help="default: pqc; with --container v2 it follows the key file (hybrid key pair -> hybrid-x25519)")
    h.add_argument("--qkd-key-file", default=None)
    h.add_argument("--out", default=None)
    h.add_argument("--backend", default="auto", choices=BACKENDS)
    h.add_argument("--gcm", action="store_true")
    h.add_argument("--ct-file", default=None, help="write the KEM ciphertext to this separate file")
    h.add_argument("--sign", default=None, metavar="SENDER.sk", help="sign with this signing key (.sk, or .sigsk.enc with --container v2)")
    h.add_argument("--sig-out", default=None, help="signature file (default <stego>.sig)")
    h.add_argument("--ecc", action="store_true", help="container v2: add Reed-Solomon parity (fixes a few wrong bytes after noise; costs about 12.5%% of capacity). The receiver must pass --ecc too")
    h.set_defaults(fn=cmd_hide)
    e = sub.add_parser("extract")
    e.add_argument("--stego", required=True)
    e.add_argument("--dk", required=True)
    e.add_argument("--qkd-key-file", default=None)
    e.add_argument("--out", default=None)
    e.add_argument("--backend", default="auto", choices=BACKENDS)
    e.add_argument("--ct-file", default=None, help="read the KEM ciphertext from this file")
    e.add_argument("--verify", nargs="?", const=True, default=None, metavar="SENDER.vk",
                   help="check the sender signature. v1: give SENDER.vk. v2: no value, use --pin-store and --sender")
    e.add_argument("--pin-store", default=None, help="container v2: pins.json with the pinned sender keys")
    e.add_argument("--sender", default=None, help="container v2: name of the pinned sender")
    e.add_argument("--sig-file", default=None, help="signature file (default <stego>.sig); container v1 only")
    e.add_argument("--ek", default=None, help="receiver public key; REQUIRED with --container v2")
    e.add_argument("--ecc", action="store_true", help="container v2: the file was hidden with --ecc")
    e.set_defaults(fn=cmd_extract)
    c = sub.add_parser("capacity")
    c.add_argument("--carrier", required=True)
    c.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    c.set_defaults(fn=cmd_capacity)
    q = sub.add_parser("qkd-keyfile")
    q.add_argument("--out", default="sim_qkd.key")
    q.set_defaults(fn=cmd_qkd)
    sub.add_parser("selftest").set_defaults(fn=cmd_selftest)
    return ap


def main(argv=None):
    global F
    a = build_parser().parse_args(argv)
    if a.mock:
        import facade_v2_mock as M
        F = M
        print("*** MOCK MODE: no real cryptography, results are not secure ***", file=sys.stderr)
    elif a.container == "v2":
        import facade_cv2 as V2
        F = V2
    else:
        F = R
    try:
        a.fn(a)
    except R.FacadeError as exc:
        print("Error: %s" % exc, file=sys.stderr)
        return R.exit_code_for(exc)
    except KeyboardInterrupt:
        print("Cancelled.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

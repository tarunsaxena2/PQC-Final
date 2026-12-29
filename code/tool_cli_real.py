r"""Command-line tool (real): keygen, hide, extract, capacity, backends, qkd-keyfile, selftest.

    python code\tool_cli_real.py backends
    python code\tool_cli_real.py keygen --level 768 --out keys [--hybrid] [--backend auto]
    python code\tool_cli_real.py hide --carrier audio\carriers\speech1.wav --file secret.txt --ek keys\receiver_768.ek --mode pqc --out stego.wav
    python code\tool_cli_real.py extract --stego stego.wav --dk keys\receiver_768.dk.enc --out recovered.txt
    python code\tool_cli_real.py capacity --carrier audio\carriers\speech1.wav
    python code\tool_cli_real.py qkd-keyfile --out sim_qkd.key          (simulated QKD key: a SIMULATION)
    python code\tool_cli_real.py selftest
The passphrase (at least 12 characters for new keys) is asked with a hidden prompt, never taken from the command line. For scripts
and tests only, set the environment variable PQC_STEGO_PASSPHRASE. Exit codes: 0 ok, 1 cancelled, 2 error.
"""
import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import facade_real as F  # noqa: E402

ENV_PASSPHRASE = "PQC_STEGO_PASSPHRASE"
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")


def ask_passphrase(confirm=False):
    env = os.environ.get(ENV_PASSPHRASE)
    if env:
        return env
    try:
        p = getpass.getpass("Passphrase (new keys need at least 12 characters): ")
        if confirm and getpass.getpass("Repeat passphrase: ") != p:
            raise F.FacadeError("The two passphrases differ.")
        return p
    except (KeyboardInterrupt, EOFError):
        print("Cancelled.")
        sys.exit(1)


def need_file(path, what):
    if not Path(path).is_file():
        raise F.FacadeError("%s not found: %s" % (what, path))


def cmd_backends(a):
    for name in ("liboqs", "openssl", "pure-python"):
        try:
            print("  %-12s available   %s" % (name, F.backend_banner(name)))
        except F.FacadeError:
            print("  %-12s NOT available" % name)
    print(F.backend_banner("auto"))


def cmd_keygen(a):
    p = ask_passphrase(confirm=True)
    ek, dk = F.keygen(a.level, a.out, p, backend=a.backend, hybrid=a.hybrid)
    print(F.backend_banner(a.backend))
    print("Public key (share with the sender):   %s" % ek)
    print("Secret key (keep private, encrypted): %s" % dk)


def cmd_hide(a):
    need_file(a.carrier, "carrier")
    need_file(a.file, "file to hide")
    need_file(a.ek, "public key file")
    out = F.hide(a.carrier, a.file, a.ek, a.level, a.mode, qkd_key_file=a.qkd_key_file, out=a.out,
                 backend=a.backend, gcm=a.gcm)
    print(F.backend_banner(a.backend))
    print("Stego file written: %s" % out)


def cmd_extract(a):
    need_file(a.stego, "stego file")
    need_file(a.dk, "secret key file")
    out = F.extract(a.stego, a.dk, ask_passphrase(), qkd_key_file=a.qkd_key_file, out=a.out, backend=a.backend)
    print("File recovered: %s" % out)


def cmd_capacity(a):
    need_file(a.carrier, "carrier")
    cap = F.capacity(a.carrier)
    print("Total capacity: %d bytes (header + body)" % cap)
    for mode in ("pqc", "hybrid-qkdsim", "hybrid-x25519"):
        for gcm in (False, True):
            print("  largest file, level %d, %-14s %-9s: %d bytes" % (
                a.level, mode, "GCM" if gcm else "CBC+HMAC", F.max_payload_bytes(a.carrier, a.level, mode, gcm)))


def cmd_qkd(a):
    from key_layer import write_qkd_keyfile
    p = write_qkd_keyfile(a.out)
    print("Simulated-QKD key file written: %s" % p)
    print("This is a SIMULATION shared out of band. It is not quantum security.")


def cmd_selftest(a):
    sys.exit(subprocess.run([sys.executable, str(HERE / "e2e_real_modes.py")]).returncode)


def build_parser():
    ap = argparse.ArgumentParser(description="PQC (ML-KEM) hybrid audio steganography tool")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backends").set_defaults(fn=cmd_backends)
    k = sub.add_parser("keygen")
    k.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    k.add_argument("--out", default="keys")
    k.add_argument("--backend", default="auto", choices=BACKENDS)
    k.add_argument("--hybrid", action="store_true", help="hybrid X25519 + ML-KEM-768 key pair (level 768)")
    k.set_defaults(fn=cmd_keygen)
    h = sub.add_parser("hide")
    h.add_argument("--carrier", required=True)
    h.add_argument("--file", required=True)
    h.add_argument("--ek", required=True)
    h.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    h.add_argument("--mode", default="pqc", choices=("pqc", "hybrid-x25519", "hybrid-qkdsim"))
    h.add_argument("--qkd-key-file", default=None)
    h.add_argument("--out", default=None)
    h.add_argument("--backend", default="auto", choices=BACKENDS)
    h.add_argument("--gcm", action="store_true", help="AES-GCM instead of AES-CBC + HMAC")
    h.set_defaults(fn=cmd_hide)
    e = sub.add_parser("extract")
    e.add_argument("--stego", required=True)
    e.add_argument("--dk", required=True)
    e.add_argument("--qkd-key-file", default=None)
    e.add_argument("--out", default=None)
    e.add_argument("--backend", default="auto", choices=BACKENDS)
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
    a = build_parser().parse_args(argv)
    try:
        a.fn(a)
    except F.FacadeError as exc:
        print("Error: %s" % exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Cancelled.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

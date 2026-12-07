"""Key-layer command line (Vaibhav). Run from the project root:

    python code/key_layer_cli.py backends
    python code/key_layer_cli.py keygen --level 768 --backend auto --out keys
    python code/key_layer_cli.py selftest
    python code/key_layer_cli.py qkd-keyfile --out sim_qkd.key

The passphrase is typed at the prompt, or read from the environment variable named by
--passphrase-env. It is never printed, logged or written anywhere else.
"""
import argparse
import getpass
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from key_layer.dk_storage import MIN_PASSPHRASE  # noqa: E402
from key_layer.interface import KeyLayerError, write_qkd_keyfile, zeroise_all  # noqa: E402
from key_layer.keygen_tool import decapsulate_from_file, encapsulate_to_file_key, generate_receiver_keys  # noqa: E402
from key_layer.selector import ALL_NAMES, available_backends, backend_banner, select_backend  # noqa: E402


def _passphrase(args, confirm):
    if args.passphrase_env:
        v = os.environ.get(args.passphrase_env)
        if not v:
            raise KeyLayerError(f"environment variable {args.passphrase_env} is empty or not set")
        return v
    v = getpass.getpass("Passphrase for the decapsulation key file: ")
    if confirm and getpass.getpass("Repeat passphrase: ") != v:
        raise KeyLayerError("the two passphrases differ")
    return v


def cmd_backends(args):
    have = available_backends()
    print("ML-KEM back-ends on this machine:")
    for n in ALL_NAMES:
        if n in have:
            b = have[n]
            print(f"  {n:12s} available  levels {list(b.levels)}  {'(headline)' if b.headline else '(label results: ' + b.label + ')'}")
        else:
            print(f"  {n:12s} NOT available")
    print(backend_banner(select_backend("auto", 768)))


def cmd_keygen(args):
    pw = _passphrase(args, confirm=not args.passphrase_env)
    info = generate_receiver_keys(args.level, args.out, pw, backend=args.backend,
                                  restrict=args.restrict_acl, overwrite=args.overwrite, hybrid=args.hybrid_x25519)
    print(f"ML-KEM back-end: {info['label']}")
    print(f"Public key  (share with the sender): {info['ek_path']}")
    print(f"Secret key  (keep private, encrypted): {info['dk_path']}")
    if args.restrict_acl:
        print("ACL restricted to the current user." if info["acl_restricted"] else "Could not restrict the ACL (icacls failed or not Windows).")


def cmd_selftest(args):
    pw = "selftest-passphrase"
    with tempfile.TemporaryDirectory() as d:
        for level in (512, 768, 1024):
            info = generate_receiver_keys(level, d, pw, backend=args.backend, basename=f"r{level}", log2n=12)
            ct, ss1, b, _ = encapsulate_to_file_key(info["ek_path"], backend=args.backend)
            ss2, _ = decapsulate_from_file(info["dk_path"], ct, pw, backend=args.backend)
            ok = bytes(ss2) == ss1
            zeroise_all(ss2)
            print(f"ML-KEM-{level}: {'OK' if ok else 'FAIL'}  ({info['label']})")
            if not ok:
                sys.exit(1)
    print("selftest passed")


def cmd_qkd(args):
    p = write_qkd_keyfile(args.out)
    print(f"Simulated-QKD key file written: {p}")
    print("This is a SIMULATION shared out of band. It is not quantum security.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Key layer tools")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backends").set_defaults(fn=cmd_backends)
    k = sub.add_parser("keygen")
    k.add_argument("--level", type=int, default=768, choices=(512, 768, 1024))
    k.add_argument("--backend", default="auto", choices=("auto",) + ALL_NAMES)
    k.add_argument("--out", default="keys")
    k.add_argument("--passphrase-env", default=None, help=f"read the passphrase (min {MIN_PASSPHRASE} chars) from this variable")
    k.add_argument("--restrict-acl", action="store_true", help="Windows: also restrict the dk file with icacls")
    k.add_argument("--overwrite", action="store_true")
    k.add_argument("--hybrid-x25519", action="store_true", help="hybrid X25519 + ML-KEM-768 key pair (level 768 only)")
    k.set_defaults(fn=cmd_keygen)
    s = sub.add_parser("selftest")
    s.add_argument("--backend", default="auto", choices=("auto",) + ALL_NAMES)
    s.set_defaults(fn=cmd_selftest)
    q = sub.add_parser("qkd-keyfile")
    q.add_argument("--out", default="sim_qkd.key")
    q.set_defaults(fn=cmd_qkd)
    args = ap.parse_args(argv)
    try:
        args.fn(args)
    except KeyLayerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()

<<<<<<< HEAD
r"""
tool_cli.py - CLI for keygen / hide / extract on top of the facade (interface v2).

Currently imports facade_mock (MOCK, no real crypto or audio). On integration day only the import line changes.

Usage (cmd or PowerShell, venv active):
  python code\tool_cli.py keygen --level 768 --out-dir keys            (asks for a passphrase twice)
  python code\tool_cli.py hide --carrier C --file F --ek EK --level 768 --mode pqc
  python code\tool_cli.py extract --stego S --dk DK                    (asks for the passphrase)

The passphrase is never a command-line argument (it would stay in the shell history). It is asked with a
hidden prompt. For scripts and tests only, the environment variable PQC_STEGO_PASSPHRASE is used if set.
With PQC_STEGO_NO_PROMPT=1, or when stdin is not a terminal, a missing passphrase is an error (exit 1), never a prompt.
Exit code 0 on success, 1 on a clean error, 2 on bad arguments.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path
=======
"""
tool_cli.py - CLI for keygen / hide / extract on top of the facade.

Currently imports facade_mock (MOCK, no real crypto or audio). When the real
facade is integrated on Day 4, only the import line below changes.

Usage (cmd, venv active):
  python code\\tool_cli.py keygen --level 768 --out-dir tmp_test\\keys
  python code\\tool_cli.py hide --carrier C --file F --ek EK --level 768 --mode pqc
  python code\\tool_cli.py extract --stego S --dk DK
Exit code 0 on success, 1 on a clean error, 2 on bad arguments.
"""
import argparse
import sys
>>>>>>> origin/main

import facade_mock as facade  # swap for the real facade on integration day

MODE_CHOICES = sorted(facade.MODES)
<<<<<<< HEAD
BACKEND_CHOICES = list(facade.BACKENDS) + ["pure"]
ENV_PASSPHRASE = "PQC_STEGO_PASSPHRASE"
ENV_NO_PROMPT = "PQC_STEGO_NO_PROMPT"   # set to 1 to forbid prompting (tests, scripts)


def ask_passphrase(confirm):
    env = os.environ.get(ENV_PASSPHRASE)
    if env:
        return env
    # getpass reads the console directly on Windows, even when stdin is redirected, so a test or
    # script would wait forever. These two cases fail at once instead of prompting.
    if os.environ.get(ENV_NO_PROMPT) or not sys.stdin.isatty():
        raise facade.FacadeError("No passphrase given. Set %s or run this in a terminal." % ENV_PASSPHRASE)
    first = getpass.getpass("Passphrase (at least %d characters): " % facade.MIN_PASSPHRASE)
    if confirm and getpass.getpass("Repeat passphrase: ") != first:
        raise facade.FacadeError("The two passphrases are not the same.")
    return first
=======
>>>>>>> origin/main


def build_parser():
    ap = argparse.ArgumentParser(prog="tool_cli.py")
    sub = ap.add_subparsers(dest="cmd", required=True)

    k = sub.add_parser("keygen", help="generate the receiver's ek / dk files")
    k.add_argument("--level", type=int, choices=facade.LEVELS, default=768)
    k.add_argument("--out-dir", required=True)
<<<<<<< HEAD
    k.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
=======
>>>>>>> origin/main

    h = sub.add_parser("hide", help="hide a file in a carrier")
    h.add_argument("--carrier", required=True)
    h.add_argument("--file", required=True)
    h.add_argument("--ek", required=True)
    h.add_argument("--level", type=int, choices=facade.LEVELS, default=768)
    h.add_argument("--mode", choices=MODE_CHOICES, default="pqc")
    h.add_argument("--qkd-key-file", default=None,
                   help="simulated-QKD key file (hybrid-qkdsim only, simulation)")
    h.add_argument("--out", default=None)
<<<<<<< HEAD
    h.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
=======
>>>>>>> origin/main

    e = sub.add_parser("extract", help="extract a hidden file")
    e.add_argument("--stego", required=True)
    e.add_argument("--dk", required=True)
    e.add_argument("--qkd-key-file", default=None)
    e.add_argument("--out", default=None)
<<<<<<< HEAD
    e.add_argument("--backend", choices=BACKEND_CHOICES, default="auto")
=======
>>>>>>> origin/main
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
<<<<<<< HEAD
        print(facade.backend_banner(args.backend))
        if args.cmd == "keygen":
            ek, dk = facade.keygen(args.level, args.out_dir, ask_passphrase(confirm=True), backend=args.backend)
            print("ek:", ek)
            print("dk:", dk, "(private key, keep it secret)")
        elif args.cmd == "hide":
            out = facade.hide(args.carrier, args.file, args.ek, args.level, args.mode,
                              qkd_key_file=args.qkd_key_file, out=args.out, backend=args.backend)
            print("stego written:", out)
        else:
            for label, path in (("stego file", args.stego), ("private key file", args.dk)):
                if not Path(path).is_file():  # check before asking for the passphrase
                    raise facade.FacadeError("%s not found: %s" % (label, path))
            out = facade.extract(args.stego, args.dk, ask_passphrase(confirm=False),
                                 qkd_key_file=args.qkd_key_file, out=args.out, backend=args.backend)
=======
        if args.cmd == "keygen":
            ek, dk = facade.keygen(args.level, args.out_dir)
            print("ek:", ek)
            print("dk:", dk)
        elif args.cmd == "hide":
            out = facade.hide(args.carrier, args.file, args.ek, args.level,
                              args.mode, qkd_key_file=args.qkd_key_file, out=args.out)
            print("stego written:", out)
        else:
            out = facade.extract(args.stego, args.dk,
                                 qkd_key_file=args.qkd_key_file, out=args.out)
>>>>>>> origin/main
            print("extracted:", out)
    except facade.FacadeError as err:
        print("ERROR:", err)
        return 1
    except OSError as err:
        print("ERROR: file problem -", err)
        return 1
<<<<<<< HEAD
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled. Nothing was written.")
        return 1
=======
>>>>>>> origin/main
    return 0


if __name__ == "__main__":
    sys.exit(main())

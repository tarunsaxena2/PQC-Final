"""Key-layer command line (Vaibhav). Run from the project root:

    python code/key_layer_cli.py backends
    python code/key_layer_cli.py keygen --level 768 --backend auto --out keys
    python code/key_layer_cli.py selftest
    python code/key_layer_cli.py qkd-keyfile --out sim_qkd.key

Week 5 (v8) additions:
    python code/key_layer_cli.py sig-keygen --alg ML-DSA-65 --out keys --name sender
    python code/key_layer_cli.py sig-fingerprint --vk keys/sender.sigvk
    python code/key_layer_cli.py pin-add --store pins.json --name alice --vk alice.sigvk --fingerprint xxxx-xxxx-...
    python code/key_layer_cli.py pin-list --store pins.json
    python code/key_layer_cli.py v8-selftest

keygen now makes a hybrid-x25519 key pair by default at ML-KEM-768 (use --classical for plain ML-KEM).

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
from key_layer.keys_v2 import derive_keys_v2  # noqa: E402
from key_layer import sender_auth as SA  # noqa: E402
from key_layer.selector import ALL_NAMES, available_backends, backend_banner, select_backend  # noqa: E402


def _passphrase(args, confirm, what="decapsulation key file"):
    if args.passphrase_env:
        v = os.environ.get(args.passphrase_env)
        if not v:
            raise KeyLayerError(f"environment variable {args.passphrase_env} is empty or not set")
        return v
    v = getpass.getpass(f"Passphrase for the {what}: ")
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
                                  restrict=args.restrict_acl, overwrite=args.overwrite,
                                  hybrid=False if args.classical else (True if args.hybrid_x25519 else None))
    print(f"ML-KEM back-end: {info['label']}")
    print("Key pair type: " + ("hybrid-x25519 (X25519 + ML-KEM-768)" if info["hybrid"] else f"plain ML-KEM-{args.level}"))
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


def cmd_sig_keygen(args):
    pw = _passphrase(args, confirm=not args.passphrase_env, what="signing key file")
    info = SA.generate_sender_keys(args.out, pw, alg=args.alg, basename=args.name, overwrite=args.overwrite)
    print(f"Algorithm: {info['alg']}")
    print(f"Verification key (give to receivers): {info['vk_path']}")
    print(f"Signing key (keep private, encrypted): {info['sk_path']}")
    print(f"Fingerprint: {info['fingerprint']}")
    print("Read the fingerprint to each receiver over a trusted channel (voice, in person). They must check it before pinning.")


def cmd_sig_fingerprint(args):
    alg, vk = SA.load_verification_key(args.vk)
    print(f"{alg}  {SA.fingerprint(alg, vk)}")


def cmd_pin_add(args):
    store = SA.PinStore(args.store)
    fp = store.add(args.name, args.vk, args.fingerprint, replace=args.replace)
    print(f"Pinned '{args.name}' in {args.store}: {fp}")


def cmd_pin_list(args):
    store = SA.PinStore(args.store)
    if not store.names():
        print("No pinned senders.")
    for n in store.names():
        print(f"{n:20s} {store.get(n)[0]}  {store.fingerprint_of(n)}")


def cmd_v8_selftest(args):
    keys = derive_keys_v2(bytes(range(32)), level=768, mode="hybrid-x25519")
    ok = keys.lengths() == {"k_aes": 32, "k_perm": 16, "k_mac": 32, "k_hdr": 16, "k_sync": 16}
    print(f"Key schedule v2 (AES-256, 5 labelled keys): {'OK' if ok else 'FAIL'}")
    keys.zeroise()
    if not ok:
        sys.exit(1)
    if not SA.available():
        print("Sender authentication: SKIPPED (ML-DSA-65 is not enabled in this liboqs build)")
        print("v8-selftest passed (without ML-DSA)")
        return
    pw = "selftest-passphrase"
    with tempfile.TemporaryDirectory() as d:
        info = SA.generate_sender_keys(d, pw, log2n=12)
        alg, vk = SA.load_verification_key(info["vk_path"])
        _, sk = SA.load_signing_key(info["sk_path"], pw)
        sig = SA.sign_container(bytes(sk), alg, b"header", b"n" * 12, b"ek")
        good = SA.verify_container(vk, alg, b"header", b"n" * 12, b"ek", sig)
        bad = SA.verify_container(vk, alg, b"headeR", b"n" * 12, b"ek", sig)
        zeroise_all(sk)
        print(f"Sender authentication ({alg}): {'OK' if good and not bad else 'FAIL'}")
        if not (good and not bad):
            sys.exit(1)
    print("v8-selftest passed")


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
    g = k.add_mutually_exclusive_group()
    g.add_argument("--hybrid-x25519", action="store_true", help="hybrid X25519 + ML-KEM-768 key pair (level 768 only; the default at 768)")
    g.add_argument("--classical", action="store_true", help="plain ML-KEM key pair, no X25519 half")
    k.set_defaults(fn=cmd_keygen)
    s = sub.add_parser("selftest")
    s.add_argument("--backend", default="auto", choices=("auto",) + ALL_NAMES)
    s.set_defaults(fn=cmd_selftest)
    q = sub.add_parser("qkd-keyfile")
    q.add_argument("--out", default="sim_qkd.key")
    q.set_defaults(fn=cmd_qkd)
    sk = sub.add_parser("sig-keygen", help="create the sender's ML-DSA signing key pair")
    sk.add_argument("--alg", default=SA.DEFAULT_SIG_ALG, choices=tuple(SA.SIG_ALGS))
    sk.add_argument("--out", default="keys")
    sk.add_argument("--name", default="sender")
    sk.add_argument("--passphrase-env", default=None, help=f"read the passphrase (min {MIN_PASSPHRASE} chars) from this variable")
    sk.add_argument("--overwrite", action="store_true")
    sk.set_defaults(fn=cmd_sig_keygen)
    sf = sub.add_parser("sig-fingerprint", help="print the fingerprint of a verification key file")
    sf.add_argument("--vk", required=True)
    sf.set_defaults(fn=cmd_sig_fingerprint)
    pa = sub.add_parser("pin-add", help="pin a sender's verification key (fingerprint must be typed in)")
    pa.add_argument("--store", default="pins.json")
    pa.add_argument("--name", required=True)
    pa.add_argument("--vk", required=True)
    pa.add_argument("--fingerprint", required=True, help="the fingerprint you were told over a trusted channel")
    pa.add_argument("--replace", action="store_true")
    pa.set_defaults(fn=cmd_pin_add)
    pl = sub.add_parser("pin-list", help="list pinned senders")
    pl.add_argument("--store", default="pins.json")
    pl.set_defaults(fn=cmd_pin_list)
    sub.add_parser("v8-selftest", help="check key schedule v2 and sender authentication").set_defaults(fn=cmd_v8_selftest)
    args = ap.parse_args(argv)
    try:
        args.fn(args)
    except KeyLayerError as exc:           # SenderAuthError is a KeyLayerError
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()

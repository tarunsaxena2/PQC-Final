"""check_v3_contract.py - does code/container_v3.py match what the glue and the tests expect? Run from the repo root."""
import hashlib
import hmac
import importlib
import inspect
import os
import sys
from pathlib import Path

root = Path.cwd()
sys.path.insert(0, str(root / "code"))
sys.path.insert(0, str(root / "tests"))
results = []


def check(name, cond, hint=""):
    results.append(bool(cond))
    print(("PASS  " if cond else "FAIL  ") + name + ("" if cond else "   -> " + hint))


def load(name):
    try:
        return importlib.import_module(name)
    except Exception as e:                       # noqa: BLE001
        check(f"import {name}", False, f"{type(e).__name__}: {e}")
        return None


def params(fn):
    return list(inspect.signature(fn).parameters)


v3 = load("container_v3")
if v3 is not None:
    print("container_v3 from:", v3.__file__)
    check("derive_mask_seed exists", hasattr(v3, "derive_mask_seed"), "run scratch\\patch_mask_seed.py")
    check("pack_v3 takes mask_seed", hasattr(v3, "pack_v3") and "mask_seed" in params(v3.pack_v3), "run scratch\\patch_mask_seed.py")
    check("read_blob takes mask_seed", hasattr(v3, "read_blob") and "mask_seed" in params(v3.read_blob), "run scratch\\patch_mask_seed.py")
    if hasattr(v3, "derive_mask_seed"):
        sk, ek = os.urandom(32), os.urandom(1184)
        expect = hmac.new(sk, b"PQC-STEGO container-mask v3" + hashlib.sha256(ek).digest(), hashlib.sha256).digest()
        check("derive_mask_seed equals Vaibhav's formula", v3.derive_mask_seed(sk, ek) == expect, "wrong label or hash")
glue = load("container_v3_glue")
if glue is not None:
    check("glue seal() takes stego_key", "stego_key" in params(glue.seal), "the glue is not the final version")
    check("glue open_container() takes stego_key", "stego_key" in params(glue.open_container), "the glue is not the final version")
h = load("helpers_v3")
if h is not None and v3 is not None and hasattr(v3, "derive_mask_seed"):
    try:
        seed = v3.derive_mask_seed(os.urandom(32), os.urandom(1184))
        m = h.make_message(b"hello", mask_seed=seed)
        check("round trip with a mask seed (helpers_v3 + container_v3)", h.receive(m).payload == b"hello", "")
    except Exception as e:                       # noqa: BLE001
        check("round trip with a mask seed", False, f"{type(e).__name__}: {e}")
print("\nALL GOOD" if results and all(results) else "\nSOMETHING IS WRONG: fix the FAIL lines above")
sys.exit(0 if results and all(results) else 1)
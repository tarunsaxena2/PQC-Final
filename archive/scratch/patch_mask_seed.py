"""Make container_v3.py, helpers_v3.py and test_v3_basic.py use mask_seed (Vaibhav's rule). Safe to run twice."""
import re
from pathlib import Path

ROOT = Path.cwd()
HELPER = '''def derive_mask_seed(stego_key, ek):
    """Mask seed from the shared stego key: HMAC-SHA256(stego_key, label + SHA256(ek)). The label differs from the
    position seed's label, so the raw stego key is never used twice."""
    return hmac.new(bytes(stego_key), b"PQC-STEGO container-mask v3" + hashlib.sha256(bytes(ek)).digest(),
                    hashlib.sha256).digest()


'''


def read(p):
    with open(ROOT / p, encoding="utf-8-sig", newline="") as f:
        return f.read()


def write(p, t):
    with open(ROOT / p, "w", encoding="utf-8", newline="") as f:
        f.write(t)


p = "code/container_v3.py"
if not (ROOT / p).exists():
    print(p, ": MISSING - create it from Day 2 of the Week 6 message, then run this again")
else:
    t = read(p)
    if "def derive_mask_seed" in t:
        print(p, ": already has derive_mask_seed")
    elif "def _mask(" not in t:
        print(p, ": layout differs from the original: edit by hand (add derive_mask_seed, rename stego_key to mask_seed)")
    else:
        t = t.replace("stego_key", "mask_seed")
        if "import hmac" not in t:
            t = re.sub(r"import hashlib(\r?\n)", r"import hashlib\1import hmac\1", t, count=1)
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.replace("def _mask(", HELPER.replace("\n", nl) + "def _mask(", 1)
        write(p, t)
        print(p, ": patched (mask_seed parameter, derive_mask_seed added)")
for p in ("tests/helpers_v3.py", "tests/test_v3_basic.py"):
    if not (ROOT / p).exists():
        print(p, ": MISSING - create it from Day 2 of the Week 6 message")
        continue
    t = read(p)
    if "stego_key" in t:
        write(p, t.replace("stego_key", "mask_seed"))
        print(p, ": renamed stego_key to mask_seed")
    else:
        print(p, ": nothing to rename")
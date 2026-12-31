import re
from pathlib import Path

p = Path("notes/week6/replay_spec_v3.md")
if not p.exists():
    raise SystemExit("spec not found: create it first (Day 1 spec command)")
t = p.read_text(encoding="utf-8-sig")
if "## 10. Stego key" in t:
    raise SystemExit("already updated")
t = re.sub(r"(?m)^\| key blob mask from the receiver public key \|.*$",
           "| key blob mask from the receiver public key | mask seed derived from the shared stego key (R-7, F-11) |", t)
t = re.sub(r"(?m)^\| R-7 \|.*$",
           '| R-7 | Blob mask | AGREED with Vaibhav: mask_seed = HMAC-SHA256(stego_key, "PQC-STEGO container-mask v3" + SHA256(ek)); '
           'mask = SHAKE-256("PQCS3-blob-mask" + len(mask_seed) + mask_seed + ek). The audio layer derives its positions with a different '
           'label, so the raw stego key is not used twice. The glue parameter is called stego_key | Vaibhav (agreed), Yatharth, Tarun |', t)
t = t.rstrip() + (
    "\n\n## 10. Stego key (F-11) and the mask\n"
    "One stego key file (32 bytes). Two different subkeys come from it, never the raw key twice: the audio layer derives the key blob "
    "positions with its own label; the container derives derive_mask_seed(stego_key, ek) = HMAC-SHA256(stego_key, "
    '"PQC-STEGO container-mask v3" + SHA256(ek)). Tests may omit the stego key (then the mask depends on ek alone). The receiver-key '
    "check (F-04) is done inside facade_cv2.hide before encapsulation, so the glue takes no receiver pins.\n")
p.write_text(t, encoding="utf-8")
print("spec updated: R-7 and section 10")
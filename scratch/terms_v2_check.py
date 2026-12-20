import html
import re
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as z:
    xml = z.read("word/document.xml").decode("utf-8")
text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml)))

TERMS = {
    "Reed-Solomon": [r"Reed-Solomon", r"Reed Solomon", r"\bRS code", r"\bRS\b"],
    "sync marker": [r"sync marker", r"sync-marker", r"synchroni[sz]ation marker"],
    "masked header / key blob": [r"masked header", r"key blob", r"masked key", r"key material"],
    "low-payload policy": [r"low-payload", r"low payload", r"payload cap", r"30 ?%"],
    "guard frame": [r"guard frame"],
    "error correction": [r"\bECC\b", r"error[- ]correct"],
    "private cover": [r"private cover", r"cover reuse", r"cover audio"],
}
for term, variants in TERMS.items():
    counts = {v: len(re.findall(v, text, flags=re.I)) for v in variants}
    used = [v for v, n in counts.items() if n]
    print(f"\n{term}: " + ", ".join(f"{v}={n}" for v, n in counts.items() if n) or "none")
    if not used:
        print("   NOT FOUND: add it where V8 is described, or it is missing from the report")
    elif term != "error correction" and len([v for v in used if not v.startswith(r"\b")]) > 1:
        print("   CHECK: several wordings for one idea; pick one term and use it everywhere")

print("\n== sentences about key-derived things (must say WHICH key)")
for s in re.split(r"(?<=[.!?])\s+", text):
    if re.search(r"key[- ]derived|derived from the (public )?key|keyed position", s, flags=re.I):
        print("  ...", s.strip()[:230])
print("\n== claims that must only appear inside a denial")
for pat in (r"undetectable", r"invisible", r"stealth", r"cannot be detected", r"unbreakable"):
    for m in re.finditer(pat, text, flags=re.I):
        s = max(0, m.start() - 90)
        print(f"  {pat}: ...{text[s:m.end() + 60]}".replace("\n", " "))
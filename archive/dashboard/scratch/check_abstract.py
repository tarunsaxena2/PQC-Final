import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
words = len(text.split())
print(f"{words} words (limit 250): {'OK' if words <= 250 else 'TOO LONG'}")
checks = [("PQC sends more bytes than BB84", [r"more bytes", r"BB84"]),
          ("key exchange is a small share of latency", [r"latency", r"small|minor|only|share"]),
          ("no quantum hardware", [r"hardware"]),
          ("software deployment", [r"software|deploy"]),
          ("simulation is labelled", [r"simulat"])]
for label, pats in checks:
    ok = all(re.search(p, text, re.I) for p in pats)
    print(f"  {'ok     ' if ok else 'MISSING'}  {label}")
if re.search(r"quantum security", text, re.I):
    print("  CHECK    'quantum security' appears: it must only appear in a 'does not provide' sentence")
if re.search(r"\[[A-Z0-9_]+\]", text):
    print("  CHECK    unfilled [SLOTS] remain")
nums = sorted({n.rstrip(".,") for n in re.findall(r"\d[\d,\.]*%?", text)})
print("numbers to tie to claims-register rows:", ", ".join(nums) if nums else "none")
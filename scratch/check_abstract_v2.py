import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
words = len(text.split())
print(f"{words} words (limit 250): {'OK' if words <= 250 else 'TOO LONG'}")
needs = [("sender authentication", r"signature|authent"), ("AES-256", r"AES-256"), ("header or magic removed", r"magic|header"),
         ("PQC sends more bytes", r"more bytes"), ("key exchange small share of latency", r"latency"),
         ("simulation labelled", r"simulat"), ("limit stated (not undetectable)", r"not .*undetectable|do not make|does not make")]
for label, pat in needs:
    print(f"  {'ok     ' if re.search(pat, text, re.I) else 'MISSING'}  {label}")
for pat in (r"undetectable", r"invisible", r"cannot be detected", r"unbreakable", r"quantum security"):
    if re.search(pat, text, re.I):
        print(f"  CHECK    '{pat}' appears: allowed only inside a sentence that denies it")
if re.search(r"\[[A-Z0-9_ ]+\]", text):
    print("  CHECK    unfilled [SLOTS] remain")
print("numbers for the claims register:", ", ".join(sorted({n.rstrip('.,') for n in re.findall(r'\d[\d,\.]*%?', text)})) or "none")
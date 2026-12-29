import html
import re
import sys
import zipfile
from collections import Counter

with zipfile.ZipFile(sys.argv[1]) as z:
    xml = z.read("word/document.xml").decode("utf-8")
xml = re.sub(r"</w:p>", "\n", xml)
text = html.unescape(re.sub(r"<[^>]+>", "", xml))
print(f"{len(text.split())} words")

STALE = [
    (r"Python 3\.1[0-3]", "older Python version"),
    (r"\bLinux\b", "Linux wording (fine only in a 'not tested on Linux' sentence)"),
    (r"\bWSL\b|\bDocker\b", "WSL / Docker"),
    (r"\b100 runs\b|\b5 trials\b", "old trial counts"),
    (r"four experiments", "old experiment count"),
    (r"32[- ]?(?:B|bytes?)[^.]{0,30}HKDF|HKDF[^.]{0,40}32[- ]?(?:B|bytes?)\b", "32-byte HKDF (now 64 B)"),
    (r"51,?660", "capacity 51,660"),
    (r"51,?652", "capacity 51,652 (only one of the two may appear)"),
    (r"no integrity|without integrity", "old 'no integrity' claim"),
    (r"os\.urandom[^.]{0,60}throughout|throughout[^.]{0,60}os\.urandom", "old 'os.urandom throughout' claim"),
    (r"quantum security", "check: a simulation must never be called quantum security"),
    (r"cryptography\s*(?:>=\s*47|50\.0\.2)", "cryptography version"),
    (r"liboqs 0\.16\.0 with ML-KEM only", "old liboqs note"),
]
print("\n== stale or risky text")
for pat, label in STALE:
    hits = list(re.finditer(pat, text, flags=re.I))
    print(f"{len(hits):3d}  {label}")
    for m in hits[:3]:
        s = max(0, m.start() - 40)
        print("       ...", text[s:m.end() + 40].replace("\n", " "), "...")

heads = list(re.finditer(r"(?im)^\s*(references|bibliography)\s*$", text))
if heads:
    body = text[:heads[-1].start()]
else:
    body = text
    print("\nWARNING: no 'References' heading found, so the reference list itself may count as citations")
cited = set()
for group in re.findall(r"\[([\d,\s\u2013\u2014\-]+)\]", body):
    for part in re.split(r"[,\s]+", group.strip()):
        m = re.fullmatch(r"(\d+)[\u2013\u2014\-](\d+)", part)
        if m:
            cited.update(range(int(m[1]), int(m[2]) + 1))
        elif part.isdigit():
            cited.add(int(part))
print("\n== citations")
print("never cited:", sorted(set(range(1, 37)) - cited) or "none")
print("out of range:", sorted(n for n in cited if n < 1 or n > 36) or "none")

cnt = Counter()
for m in re.finditer(r"\b(Figure|Fig\.|Table|Equation|Eq\.|Section)\s+(\d+(?:\.\d+)*[a-z]?)", text):
    cnt[({"Fig.": "Figure", "Eq.": "Equation"}.get(m.group(1), m.group(1)), m.group(2))] += 1
print("\n== mentioned only once (a caption and at least one reference are expected; check each)")
for (kind, num), n in sorted(cnt.items()):
    if n == 1:
        print(f"  {kind} {num}")
import html
import re
import sys
import zipfile
from collections import Counter

path = sys.argv[1]

with zipfile.ZipFile(path) as z:
    xml = z.read("word/document.xml").decode("utf-8")

xml = re.sub(r"</w:p>", "\n", xml)
text = html.unescape(re.sub(r"<[^>]+>", "", xml))

print(f"Total words: {len(text.split())}")

heads = list(re.finditer(
    r"(?im)^\s*(references|bibliography)\s*$", text
))

if heads:
    body = text[:heads[-1].start()]
else:
    body = text
    print("WARNING: References heading not found.")

cited = set()

for group in re.findall(r"\[([\d,\s\u2013\u2014-]+)\]", body):
    for part in re.split(r"[,\s]+", group.strip()):
        m = re.fullmatch(r"(\d+)[\u2013\u2014-](\d+)", part)
        if m:
            cited.update(range(int(m[1]), int(m[2]) + 1))
        elif part.isdigit():
            cited.add(int(part))

print("\n== Citations ==")
print("Never cited:", sorted(set(range(1, 37)) - cited) or "none")
print("Out of range:", sorted(n for n in cited if n < 1 or n > 36) or "none")

cnt = Counter()

pattern = r"\b(Figure|Fig\.|Table|Equation|Eq\.|Section)\s+(\d+(?:\.\d+)*[a-z]?)"

for m in re.finditer(pattern, text, re.I):
    kind = {"Fig.": "Figure", "Eq.": "Equation"}.get(m.group(1), m.group(1))
    cnt[(kind, m.group(2))] += 1

print("\n== References mentioned only once ==")

for (kind, num), count in sorted(cnt.items()):
    if count == 1:
        print(f"{kind} {num}")

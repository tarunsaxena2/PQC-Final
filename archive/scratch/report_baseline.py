import html
import re
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as z:
    xml = z.read("word/document.xml").decode("utf-8")
paras = []
for p in xml.split("</w:p>"):
    style = re.search(r'<w:pStyle w:val="([^"]+)"', p)
    txt = html.unescape("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, flags=re.S))).strip()
    if txt:
        paras.append((style.group(1) if style else "", txt))
text = "\n".join(t for _, t in paras)
print(f"{len(paras)} paragraphs, {len(text.split())} words")

print("\n== headings")
for style, t in paras:
    m = re.search(r"Heading\s*([1-3])", style, flags=re.I)
    if m:
        print("  " * (int(m.group(1)) - 1) + t[:90])

print("\n== unfilled [SLOTS] (a value that must come from the final workbook)")
slots = sorted(set(re.findall(r"\[[A-Z][A-Z0-9_ /]{2,}\]", text)))
print("  ", slots or "none")

STALE = [
    (r"plaintext magic|magic value|magic string", "v1 header: remove or call it v1"),
    (r"no sender authentication|not authenticated|does not authenticate|cannot tell who sent", "v2 has sender authentication"),
    (r"AES-128", "v2 uses AES-256-GCM (v1 may still be described)"),
    (r"\bCBC\b|HMAC", "v1 encryption path"),
    (r"1,?099|1,?131|49 to 64|1,?147", "v1 header or overhead sizes"),
    (r"K_MAC", "v1 key; not used in v2"),
    (r"fixed header|fixed position", "v2 has no fixed header"),
    (r"send the ciphertext as a separate file|embed it at keyed positions", "future-work text that v2 implemented"),
    (r"\b64[- ]?(?:B|bytes?)\b", "check: HKDF output size"),
    (r"51,?660|51,?652", "capacity figure: only one may appear"),
    (r"quantum security", "never for a simulation"),
]
print("\n== sentences with old (v1) wording: each is a place to check or rewrite")
for pat, note in STALE:
    hits = [(i, t) for i, (_, t) in enumerate(paras) if re.search(pat, t, flags=re.I)]
    print(f"\n{len(hits):3d}  {pat}   -> {note}")
    for i, t in hits[:4]:
        m = re.search(pat, t, flags=re.I)
        s = max(0, m.start() - 60)
        print(f"       p{i}: ...{t[s:m.end() + 70]}...")
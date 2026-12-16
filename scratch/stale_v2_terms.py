import html
import re
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as z:
    xml = z.read("word/document.xml").decode("utf-8")
text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml)))
terms = [(r"plaintext magic|magic value", "old header: say v1, or remove"),
         (r"no sender authentication|not authenticated|does not authenticate", "old claim: v2 has authentication"),
         (r"AES-128", "v2 uses AES-256-GCM"), (r"CBC", "v1 only; check context"), (r"HMAC", "v1 only; check context"),
         (r"1,?099|1,?131", "v1 header sizes"), (r"49 to 64", "v1 body overhead"), (r"K_MAC", "v1 key; not in v2"),
         (r"64[- ]?(?:B|bytes?)", "check: HKDF output size changed in v2"),
         (r"fixed header", "check: v2 has no fixed header"), (r"quantum security", "never for a simulation")]
for pat, note in terms:
    hits = list(re.finditer(pat, text, flags=re.I))
    print(f"{len(hits):3d}  {pat}   -> {note}")
    for m in hits[:3]:
        s = max(0, m.start() - 50)
        print("       ...", text[s:m.end() + 50].replace("\n", " "), "...")
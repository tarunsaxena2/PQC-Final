import re, sys
from pathlib import Path

bib = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
entries = re.split(r"(?m)^@", bib)[1:]          # entries in file order
print(f"{len(entries)} entries found (the plan expects 36)")
for n in range(19, 28):
    if n > len(entries):
        print(n, "-- not in file"); continue
    e = entries[n - 1]
    key = re.match(r"\w+\{([^,]+),", e)
    def field(name):
        m = re.search(name + r"\s*=\s*[{\"](.+?)[}\"],?\s*$", e, re.M | re.I)
        return m.group(1) if m else "-"
    print(f"[{n}] {key.group(1) if key else '?'}\n    title: {field('title')}\n    year: {field('year')}  doi: {field('doi')}  url: {field('url')}")

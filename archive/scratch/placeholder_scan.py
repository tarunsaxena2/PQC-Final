"""Scan .md, .txt and .docx files (or folders) for blanks, placeholders and banned words.
Usage: python placeholder_scan.py PATH [PATH ...] [--max-words N] [--must REGEX ...]"""
import argparse
import html
import re
import sys
import zipfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("paths", nargs="+")
ap.add_argument("--max-words", type=int)
ap.add_argument("--must", action="append", default=[], help="regex the text must contain (can be repeated)")
a = ap.parse_args()


def read(p):
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as z:
            x = z.read("word/document.xml").decode("utf-8")
        return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", x)))
    return p.read_text(encoding="utf-8-sig", errors="replace")


files = []
for s in a.paths:
    p = Path(s)
    if p.is_dir():
        files += [f for f in sorted(p.rglob("*")) if f.is_file() and f.suffix.lower() in (".md", ".txt", ".docx")
                  and not ({"venv", ".git", "archive"} & set(f.parts))]
    elif p.is_file():
        files.append(p)
    else:
        print("not found:", s)
BLANK = r"_{3,}|\[[A-Z][A-Z0-9_ /]{2,}\]|\bTBD\b|\bTODO\b|\bXXX\b|\bDRAFT\b|lorem ipsum|PATH_TO|FILL IN|\?\?\?"
BANNED = r"unhackable|unbreakable|undetectable|stealth|invisible|cannot be detected|perfectly (secure|hidden)|completely secure|100 ?% secure|quantum security"
problems = 0
for f in files:
    t = read(f)
    hits = [(no, l.strip()[:120]) for no, l in enumerate(t.splitlines(), 1) if re.search(BLANK, l)]
    bans = [(no, l.strip()[:120]) for no, l in enumerate(t.splitlines(), 1) if re.search(BANNED, l, flags=re.I)]
    words = len(t.split())
    miss = [m for m in a.must if not re.search(m, t, flags=re.I)]
    over = a.max_words is not None and words > a.max_words
    if hits or bans or miss or over:
        problems += 1
        print(f"\n== {f}  ({words} words)")
        for no, l in hits[:12]:
            print(f"  BLANK/PLACEHOLDER line {no}: {l}")
        for no, l in bans[:12]:
            print(f"  BANNED WORD       line {no}: {l}")
        for m in miss:
            print(f"  MISSING required text: {m}")
        if over:
            print(f"  TOO LONG: {words} words, limit {a.max_words}")
print(f"\n{len(files)} file(s) scanned, {problems} with problems")
sys.exit(1 if problems else 0)
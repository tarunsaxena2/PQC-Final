r"""
check_repo_hygiene.py - find the file problems that broke the team's tests: a hidden BOM (UTF-8 or UTF-16, for
example from a PowerShell > or >> redirect) and unresolved merge-conflict markers.

Run from the repo root:
  python docs\week1_week2\tools\check_repo_hygiene.py              (report only, exit code 1 if something is found)
  python docs\week1_week2\tools\check_repo_hygiene.py --fix-bom    (rewrite BOM files as plain UTF-8, no BOM)

Conflict markers are never fixed automatically: open the file, decide which side is right, then commit.
Skips .git, .venv, __pycache__ and other tool folders. Code files should be saved as plain UTF-8.
"""
import argparse
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache", ".idea", ".vscode"}
TEXT_SUFFIXES = {".py", ".md", ".csv", ".json", ".txt", ".ps1", ".cfg", ".toml", ".ini", ".yml", ".yaml", ".bib"}
TEXT_NAMES = {".gitignore", ".gitattributes"}


def files(root):
    for p in sorted(Path(root).rglob("*")):
        if p.is_file() and not (set(p.parts) & SKIP_DIRS) and (p.suffix.lower() in TEXT_SUFFIXES or p.name in TEXT_NAMES):
            yield p


def bom_kind(raw):
    if raw.startswith(b"\xef\xbb\xbf"):
        return "UTF-8 BOM"
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return "UTF-16 BOM"
    return None


def conflict_lines(text, strict):
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("<<<<<<< ") or line.startswith(">>>>>>> ") or (strict and line.rstrip() == "======="):
            hits.append(n)
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--fix-bom", action="store_true")
    a = ap.parse_args()
    problems = 0
    for p in files(a.root):
        raw = p.read_bytes()
        kind = bom_kind(raw)
        if kind:
            if a.fix_bom:
                text = raw.decode("utf-16" if kind == "UTF-16 BOM" else "utf-8-sig")
                p.write_bytes(text.encode("utf-8"))
                print("FIXED   %s  (%s removed)" % (p, kind))
            else:
                print("BOM     %s  (%s)" % (p, kind))
                problems += 1
        try:
            text = raw.decode("utf-16" if kind == "UTF-16 BOM" else "utf-8-sig")
        except UnicodeDecodeError:
            print("NOT-UTF8 %s" % p)
            problems += 1
            continue
        hits = conflict_lines(text, strict=p.suffix.lower() != ".md")
        if hits:
            print("CONFLICT %s  lines %s" % (p, ", ".join(map(str, hits[:8]))))
            problems += 1
    print("\n%s" % ("Nothing found." if problems == 0 else "%d problem(s) found." % problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

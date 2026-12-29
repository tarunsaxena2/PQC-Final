"""dup_tests.py - read-only: test-like files that share a name, and test files outside tests/ (F-15 cleanup list)."""
import hashlib
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()


def testlike(p):
    n = Path(p).name
    return p.endswith(".py") and (n.startswith("test_") or n.endswith("_test.py") or n == "conftest.py" or n.startswith("helpers"))


def digest(p):
    try:
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:10]
    except OSError:
        return "missing"


def last_author(p):
    r = subprocess.run(["git", "log", "-1", "--format=%an", "--", p], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or "?"


groups = defaultdict(list)
for f in tracked:
    if testlike(f):
        groups[Path(f).name].append(f)

out = ["# Duplicate and misplaced test files (input for the F-15 cleanup)", "",
       "The copy in tests/ is the live one. A copy elsewhere is an identical duplicate (archive it) or a different file "
       "with the same name (its owner decides).", ""]
dups = {n: fs for n, fs in sorted(groups.items()) if len(fs) > 1}
out.append(f"## Same file name in more than one place ({len(dups)} names)")
for n, fs in dups.items():
    same = len({digest(f) for f in fs}) == 1
    out.append(f"\n### {n}: " + ("identical content" if same else "DIFFERENT content"))
    for f in sorted(fs):
        out.append(f"- {f}  (sha256 {digest(f)}, last author {last_author(f)})")
outside = sorted(f for fs in groups.values() for f in fs if not f.startswith("tests/") and Path(f).name.startswith("test_"))
out.append(f"\n## test_*.py outside tests/ ({len(outside)} files): pytest from the root would collect them without testpaths")
out += [f"- {f}  (last author {last_author(f)})" for f in outside]
dest = ROOT / "notes" / "week6" / "f15_duplicate_tests.md"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
print("\nwritten", dest)
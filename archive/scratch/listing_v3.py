import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
tag = sys.argv[1] if len(sys.argv) > 1 else "v3-security-final"
src = subprocess.run(["git", "show", f"{tag}:code/container_v3.py"], cwd=ROOT, capture_output=True, text=True).stdout
if not src.strip():
    raise SystemExit(f"cannot read code/container_v3.py at {tag}: run git fetch --tags origin")
commit = subprocess.run(["git", "rev-parse", "--short", tag], cwd=ROOT, capture_output=True, text=True).stdout.strip()
tree = ast.parse(src)
parts = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
want = ["pack_v3", "read_blob", "open_sealed", "finalize"]
missing = [w for w in want if w not in parts]
if missing:
    raise SystemExit(f"not found at {tag}: {missing}")
body = "\n\n\n".join(parts[w] for w in want)
guard = parts.get("ReplayGuard", "")
commit_fn = ""
for n in ast.walk(tree):
    if isinstance(n, ast.FunctionDef) and n.name == "commit":
        commit_fn = ast.get_source_segment(src, n)
out = ROOT / "report" / "sections" / "5_3_container_v3_listing_PREVIEW.md"
out.write_text(f"Listing 5.y: container v3 at tag {tag} (commit {commit}, file code/container_v3.py)\n\n```python\n{body}\n\n\n{commit_fn}\n```\n", encoding="utf-8")
print("wrote", out)
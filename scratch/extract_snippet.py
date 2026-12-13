import inspect
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import container_crypto as cc


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


if git("status", "--porcelain", "--", "code/container_crypto.py"):
    raise SystemExit("code/container_crypto.py has uncommitted changes: commit or restore it first")
parts = [f"# Extracted from code/container_crypto.py at commit {git('rev-parse', '--short', 'HEAD')} (do not retype)\n"]
for fn in (cc.body_length, cc.pack, cc.unpack):
    src, start = inspect.getsourcelines(fn)
    parts.append(f"# lines {start}-{start + len(src) - 1}\n" + "".join(src))
out = ROOT / "report" / "snippets" / "aes_hmac_snippet.py"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(parts), encoding="utf-8")
print("wrote", out)
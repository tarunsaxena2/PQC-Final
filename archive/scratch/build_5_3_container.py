import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
TAG = sys.argv[1] if len(sys.argv) > 1 else "v2-hardening-final"

TEXT = """<!-- container-v2-uday -->
### 5.3 (container part) Encryption, integrity and sender authentication in container v2

Container v2 protects the hidden file with AES-256-GCM. The 32-byte key K_AES comes from the key layer (HKDF part of this section); the container holds no long-term key. Each hide operation uses a fresh KEM encapsulation, so K_AES is new for every message, and a fresh random 96-bit nonce is drawn from os.urandom.

The encrypted plaintext holds the version, the mode, the flags, the signature length, the signature (if any), the payload length and the payload. The associated data is the text "PQCS2", the security level and the key blob (KEM ciphertext, 32-byte slot and sealed length). The sealed block is the nonce, the ciphertext and a 16-byte tag. A change to the key blob, the level, the mode, the flags, the signature or the payload makes the tag check fail.

The receiver reads the key blob, asks the key layer for one key pair per candidate mode, and accepts the first candidate for which the tag verifies. It then parses the plaintext with bounds checks, verifies the sender signature when verification is requested, and releases the file only after all checks have passed. Every failure before the signature check gives the same error message. A signature failure gives a separate message and can only occur after the tag has verified, because the signature is inside the encrypted block.

The overhead of the container, with and without a signature, is reported in Section 6.10. Listing 5.x shows the functions as they are in the repository at tag @@TAG@@ (commit @@COMMIT@@, file code/container_v2.py).

```python
@@CODE@@
```
"""


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


src = git("show", f"{TAG}:code/container_v2.py")
if not src.strip():
    raise SystemExit(f"cannot read code/container_v2.py at {TAG}: run git fetch --tags origin")
commit = git("rev-parse", "--short", TAG).strip()
tree = ast.parse(src)
funcs = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
names = ["pack_v2", "read_blob", "open_sealed", "open_with_candidates", "finalize"]
missing = [n for n in names if n not in funcs]
if missing:
    raise SystemExit(f"functions not found at {TAG}: {missing}")
code = "\n\n\n".join(funcs[n] for n in names)
out = ROOT / "report" / "sections" / "5_3_container_v2_uday_PREVIEW.md"
out.write_text(TEXT.replace("@@TAG@@", TAG).replace("@@COMMIT@@", commit).replace("@@CODE@@", code), encoding="utf-8")
print("wrote", out, f"({len(code.splitlines())} lines of code from {TAG} {commit})")
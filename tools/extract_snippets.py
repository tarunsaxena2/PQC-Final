r"""Copy the code snippets for Chapter 5 straight from the frozen repo, so the report never shows old code.

    python tools\extract_snippets.py
Writes report\snippets\vaibhav_*.txt. Each file starts with the source path and the git commit (and tag) it was copied
from. Run it after the code is frozen (after the last code change), then rebuild the snippets if anything changes.
"""
import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "snippets"
SNIPPETS = {
    "vaibhav_5_1_kem_wrapper.txt": [("code/key_layer/liboqs_backend.py", ["keygen", "encaps", "decaps"]),
                                   ("code/key_layer/selector.py", ["select_backend"])],
    "vaibhav_5_2_derive_keys.txt": [("code/key_layer/interface.py", ["HKDF_INFO", "K_AES_LEN", "OKM_LEN", "derive_keys", "split_keys"])],
    "vaibhav_5_3_hybrid_x25519.txt": [("code/key_layer/hybrid_x25519.py", ["_combine", "keygen", "encaps", "decaps"])],
    "vaibhav_5_3_dk_storage.txt": [("code/key_layer/dk_storage.py", ["write_dk_encrypted", "read_dk_encrypted"])],
    "vaibhav_5_6_bb84.txt": [("code/key_layer/bb84_sim.py", ["bb84_session", "bb84_exchange"])],
    "vaibhav_5_x_facade_hide_extract.txt": [("code/facade_real.py", ["hide", "extract"])],
}


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ""


def source_of(path, names):
    text = Path(path).read_text(encoding="utf-8-sig")
    tree = ast.parse(text)
    wanted, found = set(names), {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in wanted:
            found[node.name] = ast.get_source_segment(text, node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                for n in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    if isinstance(n, ast.Name) and n.id in wanted:
                        found[n.id] = ast.get_source_segment(text, node)
    missing = [n for n in names if n not in found]
    if missing:
        raise SystemExit(f"{path}: not found: {', '.join(missing)}")
    return [found[n] for n in names]


def main():
    commit = git("rev-parse", "--short", "HEAD") or "unknown"
    tag = git("describe", "--tags", "--abbrev=0") or "no tag"
    OUT.mkdir(parents=True, exist_ok=True)
    for name, parts in SNIPPETS.items():
        body = []
        for rel, names in parts:
            body.append(f"# from {rel}  (commit {commit}, nearest tag {tag})")
            body.append("\n\n".join(source_of(ROOT / rel, names)))
        (OUT / name).write_text("\n\n".join(body) + "\n", encoding="utf-8")
        print("wrote", (OUT / name).relative_to(ROOT))


if __name__ == "__main__":
    main()

"""Y11: extract report snippets from the frozen audio_core.py (and container header code).
Run: py -3.14 scripts/extract_snippets.py
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "snippets"
OUT.mkdir(parents=True, exist_ok=True)


def grab(path, names, outfile, title):
    src = path.read_text(encoding="utf-8-sig")
    lines = src.splitlines()
    tree = ast.parse(src)
    parts = [f"# {title}", f"# source: {path.relative_to(ROOT).as_posix()}", ""]
    found = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            parts.append("\n".join(lines[node.lineno - 1: node.end_lineno]))
            parts.append("")
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            tgt = ast.unparse(node.targets[0])
            if any(n == tgt or tgt.startswith(n) for n in names):
                parts.append("\n".join(lines[node.lineno - 1: node.end_lineno]))
                found.add(tgt)
    (OUT / outfile).write_text("\n".join(parts), encoding="utf-8")
    missing = [n for n in names if not any(f == n or f.startswith(n) for f in found)]
    print(f"{outfile}: found {sorted(found)}" + (f" | MISSING {missing}" if missing else ""))


core = ROOT / "code" / "audio_layer" / "audio_core.py"
grab(core, ["FRAME", "perm_from_key", "_body_positions"], "5_3_permutation.txt", "Keyed permutation")
grab(core, ["capacity", "_qim_set", "_read"], "5_4_qim.txt", "QIM embed and extract (core)")
grab(core, ["_write", "clipping_count"], "5_5_dither_guard.txt", "Dither and clipping guard")
grab(core, ["embed_header", "extract_header", "embed_body", "extract_body"], "5_4_header_body.txt",
     "Header and body, two phases")
grab(core, ["check_fits", "embed_all", "free_body_bytes", "max_file_bytes"], "5_5_capacity_check.txt",
     "Capacity check before embedding")
grab(ROOT / "code" / "container.py", ["MAGIC", "Header", "header_encode", "header_decode"],
     "5_4_container_header.txt", "Container header (Uday)")


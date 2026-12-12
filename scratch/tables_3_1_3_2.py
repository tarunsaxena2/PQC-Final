import ast
import importlib.metadata as md
import os
import platform
import sys
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
lines = ["## Table 3.2 draft: modules (from the repo; fill the Owner column)", "",
         "| Module | Purpose (first docstring line) | Lines | Owner |", "|---|---|---|---|"]
for p in sorted((ROOT / "code").rglob("*.py")):
    if "__pycache__" in p.parts:
        continue
    src = p.read_text(encoding="utf-8-sig")
    try:
        doc = (ast.get_docstring(ast.parse(src)) or "").strip()
    except SyntaxError:
        doc = "(syntax error)"
    first = doc.splitlines()[0] if doc else "(no docstring: ask the owner)"
    lines.append(f"| {p.relative_to(ROOT).as_posix()} | {first} | {len(src.splitlines())} | |")

lines += ["", "## Table 3.1 draft: environment of THIS machine (use the timing-machine sheet for the report)", "",
          "| Item | Value |", "|---|---|",
          f"| Python | {sys.version.split()[0]} |", f"| OS | {platform.platform()} |",
          f"| CPU | {platform.processor() or 'n/a'} |", f"| Logical cores | {os.cpu_count()} |",
          f"| RAM (GiB) | {psutil.virtual_memory().total / 2**30:.1f} |"]
for pkg in ("cryptography", "numpy", "scipy", "psutil", "openpyxl", "matplotlib", "pytest"):
    try:
        lines.append(f"| {pkg} | {md.version(pkg)} |")
    except md.PackageNotFoundError:
        lines.append(f"| {pkg} | not installed |")
try:
    import oqs
    lines.append(f"| liboqs | {oqs.oqs_version()} |")
except Exception:
    lines.append("| liboqs | not importable here |")

text = "\n".join(lines) + "\n"
(ROOT / "report" / "tables").mkdir(parents=True, exist_ok=True)
(ROOT / "report" / "tables" / "tables_3_1_3_2_draft.md").write_text(text, encoding="utf-8")
print(text)
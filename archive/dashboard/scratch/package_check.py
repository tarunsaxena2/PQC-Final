import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
BASE = ("venv", ".git")


def find(pattern, exclude=BASE):
    return [p for p in root.rglob(pattern) if not any(x in p.parts for x in exclude)]


NOREF = BASE + ("references",)      # report-type files must not be matched inside references/
items = [("report DOCX", "*report*.docx", NOREF), ("report PDF", "*report*.pdf", NOREF),
         ("final_results.xlsx", "final_results*.xlsx", BASE), ("final_results JSON", "final_results*.json", BASE),
         ("raw log", "*raw*log*", BASE), ("requirements.txt", "requirements.txt", BASE), ("README", "README*", BASE),
         ("benchmark script", "pqc_stego_benchmark.py", BASE), ("slides", "*.pptx", BASE),
         ("backup demo video", "*.mp4", BASE), ("plagiarism report", "*plagiar*", BASE),
         ("limitations note", "*limitation*", BASE), ("verification table", "*verification*", BASE)]
print("== package check:", root)
for label, pat, exc in items:
    hits = find(pat, exc)
    print(f"  {'ok     ' if hits else 'MISSING'}  {label}" + (f"   ({hits[0].relative_to(root)})" if hits else ""))
tests = find("test_*.py")
print(f"  {'ok     ' if tests else 'MISSING'}  pytest files: {len(tests)}")
bibs = find("*.bib")
if bibs:
    n = len(re.findall(r"(?m)^@", bibs[0].read_text(encoding="utf-8-sig", errors="replace")))
    print(f"  {'ok     ' if n == 36 else 'CHECK  '}  .bib entries: {n} (expected 36)")
else:
    print("  MISSING  .bib")
refpdfs = [p for p in root.rglob("*.pdf") if "references" in p.parts and "venv" not in p.parts]
print("  info     reference PDFs:", len(refpdfs), "(target: 70% or more open access)")
print("  info     stego_samples folder:", "found" if any(p.is_dir() for p in root.rglob("stego_samples")) else "MISSING")
print("  info     optional exe:", "found" if find("*.exe") else "none")
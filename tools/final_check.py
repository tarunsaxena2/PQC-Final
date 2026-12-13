r"""Final package check: the technical items of the submission checklist, as PASS / WARN / FAIL.

    python tools\final_check.py                # checks files, git state, results
    python tools\final_check.py --run-tests    # also runs the whole pytest suite (about a minute)
Exit code 1 if anything FAILS. WARN items are for you to look at.
"""
import argparse
import glob
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
SECRET_PATTERNS = (".dk.enc", "sim_qkd.key", "keys/", "venv/", "__pycache__", ".pyc")
LOCAL_PATTERNS = ("demo_out/", "references_local/", "dist/", "build/")


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout


def run_checks(root=ROOT, run_tests=False):
    root = Path(root)
    out = []

    def add(name, status, detail=""):
        out.append((name, status, detail))
    tracked = git(root, "ls-files")[1].splitlines()
    req = root / "requirements.txt"
    if not req.is_file():
        add("requirements.txt pinned", "FAIL", "missing")
    else:
        bad = [l for l in req.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.startswith("#") and "==" not in l]
        add("requirements.txt pinned", "FAIL" if bad else "PASS", f"unpinned: {bad}" if bad else "every package has ==")
    add("README.md present", "PASS" if (root / "README.md").is_file() and (root / "README.md").stat().st_size > 500 else "FAIL")
    j = root / "results" / "final_results.json"
    x = root / "results" / "final_results.xlsx"
    if j.is_file() and x.is_file():
        try:
            from key_layer import benchlib as B
            d = json.loads(j.read_text(encoding="utf-8"))
            B.validate_no_secrets(d)
            miss = [k for k in ("kex", "pipeline", "qber", "sources") if not d.get(k)]
            add("results workbook and JSON", "FAIL" if miss else "PASS", f"missing: {miss}" if miss else
                f"{len(d['kex'])} E1 rows, {len(d['pipeline'])} E2 rows, {len(d['qber'])} E4 rows, no secrets")
            add("run warnings in the workbook", "WARN" if d.get("warnings") else "PASS", "; ".join(d.get("warnings", [])))
        except ValueError as exc:
            add("results workbook and JSON", "FAIL", str(exc))
    else:
        add("results workbook and JSON", "FAIL", "run tools\\merge_final_results.py")
    for p in ("e1", "e2", "e4"):
        hits = [h for h in glob.glob(str(root / "results" / "vaibhav" / f"{p}_*.json"))]
        real = [h for h in hits if not json.loads(Path(h).read_text(encoding="utf-8")).get("meta", {}).get("dry_run")]
        add(f"real {p.upper()} result file", "PASS" if real else "FAIL", Path(real[-1]).name if real else "none")
    for label, pat, n in (("report tables", "report/tables/vaibhav_*.md", 8), ("report figures", "report/figures/vaibhav_*.png", 6),
                          ("code snippets", "report/snippets/vaibhav_*.txt", 5), ("claims rows", "report/claims/vaibhav_claims_rows.csv", 1)):
        c = len(glob.glob(str(root / pat)))
        add(label, "PASS" if c >= n else "FAIL", f"{c} found, need {n}")
    leaked = [t for t in tracked if any(p in t.replace("\\", "/") for p in SECRET_PATTERNS)]
    add("no keys, venv or caches tracked by git", "FAIL" if leaked else "PASS", ", ".join(leaked[:5]))
    local = [t for t in tracked if any(p in t.replace("\\", "/") for p in LOCAL_PATTERNS)]
    add("no local output folders tracked", "WARN" if local else "PASS",
        (", ".join(local[:4]) + " ... move reference PDFs to references\\ and ask the owner about generated outputs") if local else "")
    rc, grep = git(root, "grep", "-n", "-I", "^<<<<<<< ", "--", ".")
    add("no merge-conflict markers", "FAIL" if grep.strip() else "PASS", grep.strip().splitlines()[0] if grep.strip() else "")
    bom = [t for t in tracked if t.endswith((".py", ".bat")) and (root / t).is_file() and (root / t).read_bytes()[:3] == b"\xef\xbb\xbf"]
    add("no byte-order mark in .py / .bat files", "WARN" if bom else "PASS", ", ".join(bom[:5]))
    big = [t for t in tracked if (root / t).is_file() and (root / t).stat().st_size > 25_000_000]
    add("no file over 25 MB tracked", "WARN" if big else "PASS", ", ".join(big[:3]))
    tags = git(root, "tag", "-l")[1].split()
    add("tag week3-key-layer", "PASS" if "week3-key-layer" in tags else "WARN",
        "" if "week3-key-layer" in tags else "create it after committing the results")
    dirty = git(root, "status", "--porcelain")[1].strip()
    add("working tree committed", "WARN" if dirty else "PASS", f"{len(dirty.splitlines())} uncommitted change(s)" if dirty else "")
    add("Python version", "PASS" if sys.version_info[:2] == (3, 14) else "WARN", sys.version.split()[0])
    if run_tests:
        r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=root, capture_output=True, text=True)
        add("full test suite", "PASS" if r.returncode == 0 else "FAIL", (r.stdout.strip().splitlines() or [""])[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-tests", action="store_true")
    a = ap.parse_args()
    results = run_checks(run_tests=a.run_tests)
    w = max(len(n) for n, _, _ in results)
    for n, s, d in results:
        print(f"  {s:<5} {n:<{w}}  {d}")
    fails = sum(s == "FAIL" for _, s, _ in results)
    print(f"\n{sum(s == 'PASS' for _, s, _ in results)} passed, {sum(s == 'WARN' for _, s, _ in results)} warnings, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

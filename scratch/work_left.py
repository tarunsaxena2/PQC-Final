"""work_left.py - read-only audit: what is done, open, blocked (Weeks 1-3 plus Week 4 prep)."""
import csv
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"venv", ".git", "__pycache__", ".pytest_cache"}
items = []


def add(week, task, status, detail="", who=""):
    items.append((week, task, status, detail, who))


def text(p):
    try:
        return (ROOT / p).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def exists(p):
    return (ROOT / p).exists()


def rglob(pattern):
    return [p for p in ROOT.rglob(pattern) if not (set(p.relative_to(ROOT).parts) & SKIP)]


def rows(p):
    t = text(p)
    return list(csv.DictReader(t.splitlines())) if t.strip() else []


def git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip()


def need(week, task, p):
    add(week, task, "DONE" if exists(p) else "OPEN", "" if exists(p) else "missing: " + p)


# ---------------------------------------------------------------- git and tests
G = "Git and tests"
branch = git("rev-parse", "--abbrev-ref", "HEAD")
dirty = [l for l in git("status", "--porcelain").splitlines() if l.strip()]
add(G, "working tree clean", "DONE" if not dirty else "PARTIAL",
    "" if not dirty else f"{len(dirty)} changed/untracked: " + "; ".join(dirty[:4]))
if (ROOT / ".git" / "MERGE_HEAD").exists():
    add(G, "merge in progress", "OPEN", "finish it: resolve conflicts, git add, git commit")
n = git("rev-list", "--count", f"origin/{branch}..HEAD")
if not n.isdigit():
    add(G, f"branch {branch} on GitHub", "OPEN", f"git push -u origin {branch}")
else:
    add(G, "all commits pushed", "DONE" if int(n) == 0 else "OPEN", "" if int(n) == 0 else f"{n} unpushed: git push")
n = git("rev-list", "--count", "HEAD..origin/main")
add(G, "up to date with origin/main", "DONE" if n == "0" else "PARTIAL", "" if n == "0" else f"{n} new commits on main: git merge origin/main")
merged = f"origin/{branch}" in git("branch", "-r", "--merged", "origin/main")
add(G, "your branch merged into main", "DONE" if merged else "OPEN", "" if merged else "open the pull request, ask Yatharth to review")
tags = git("tag", "-l").split()
freeze = [t for t in tags if t not in ("week3-container-layer", "week3-container-layer-v2", "week3-key-layer")]
add(G, "team freeze tag", "DONE" if freeze else "BLOCKED", ", ".join(freeze) if freeze else "no freeze tag yet", "Tarun")
cm = [l for l in git("grep", "-n", "-E", r"^(<<<<<<< |>>>>>>> )", "--", "*.py", "*.md", "*.csv", ".gitignore").splitlines() if l]
add(G, "no merge-conflict markers", "DONE" if not cm else "OPEN", "" if not cm else "; ".join(cm[:3]))
bom = []
for f in git("ls-files").splitlines():
    if f.endswith((".py", ".md", ".csv", ".txt", ".json")) or f == ".gitignore":
        try:
            if (ROOT / f).read_bytes()[:3] == b"\xef\xbb\xbf":
                bom.append(f)
        except OSError:
            pass
add(G, "no BOM in tracked text files", "DONE" if not bom else "OPEN", "" if not bom else f"{len(bom)} files, e.g. " + "; ".join(bom[:4]) + " (strip only the ones you own)")
r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=ROOT, capture_output=True, text=True)
lines = [l for l in r.stdout.strip().splitlines() if l.strip()]
add(G, "pytest passes", "DONE" if r.returncode == 0 else "OPEN", lines[-1] if lines else "no output")
ls = git("ls-tree", "-r", "origin/main", "--name-only")
facade = [f for f in ls.splitlines() if re.search(r"facade(?!_mock)", f)]
add(G, "real hide/extract facade on main", "DONE" if facade else "BLOCKED", ", ".join(facade[:2]), "Tarun")

# ---------------------------------------------------------------- week 1
W = "Week 1"
pk = [l for l in text("requirements.txt").splitlines() if "==" in l]
add(W, "D1 requirements.txt (3.14 wheels)", "DONE" if len(pk) >= 6 and any(l.lower().startswith("cryptography==") for l in pk) else "OPEN", f"{len(pk)} pinned packages")
need(W, "D1 AES/HMAC probe script", "scratch/aes_hmac_probe.py")
w = len(text("notes/aes_hmac_reading_notes.md").split())
add(W, "D1 AES/HMAC reading notes answered", "OPEN" if w == 0 else ("DONE" if w >= 200 else "PARTIAL"), f"{w} words (the bare template is about 85; heuristic, answer all 7 questions with line numbers)")
need(W, "D1 open-blanks file", "notes/open_blanks.md")
need(W, "D2 container interface spec", "notes/container_interface_v1.md")
need(W, "D3 overhead calculation script", "scratch/overhead.py")
v = rows("references/verification_19_27.csv")
have, ph = set(), 0
for x in v:
    try:
        have.add(int(x.get("ref_no", "").strip()))
    except ValueError:
        pass
    ph += sum(1 for val in x.values() if val and "yes_or_no" in val)
miss = sorted(set(range(19, 28)) - have)
add(W, "D4 verification table, refs 19-27", "DONE" if not miss and not ph else ("OPEN" if not have else "PARTIAL"),
    f"rows missing for refs {miss}; {ph} placeholder cell(s) 'yes_or_no' to replace")
part_c = rglob("part_C*")
add(W, "D4 QKD note part C", "DONE" if part_c else "OPEN", "" if part_c else "not written (ask Claude to draft it with sources)")
need(W, "D5 header/magic design note", "notes/header_magic_design_note.md")

# ---------------------------------------------------------------- week 2
W = "Week 2"
mods = ["code/container_header.py", "code/container_crypto.py", "code/container.py"]
add(W, "container modules", "DONE" if all(exists(m) for m in mods) else "OPEN", "")
tf = ["tests/test_t5_aes_roundtrip.py", "tests/test_t6_tamper.py", "tests/test_t11_wrong_key.py", "tests/test_t14_header.py", "tests/test_zeroise.py"]
add(W, "tests T5, T6, T11, T14, zeroise", "DONE" if all(exists(t) for t in tf) else "OPEN", ", ".join(t for t in tf if not exists(t)))
need(W, "D4 E8 prototype data", "results/e8_container_prototype.csv")
find = 0
for l in text("notes/review_tool_layer.md").splitlines():
    if l.startswith("|") and "---" not in l and "File / area" not in l:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[2]:
            find += 1
add(W, "D5 review of Tarun's tool layer", "DONE" if find else "OPEN", f"{find} findings written" if find else "notes/review_tool_layer.md is still the empty template")
pdfs = set()
for p in rglob("*.pdf"):
    if "references" in p.relative_to(ROOT).parts:
        m = re.match(r"(\d{1,2})_", p.name)
        if m:
            pdfs.add(int(m.group(1)))
nopdf = sorted(set(range(19, 28)) - pdfs)
add(W, "D5 PDFs of refs 19-27 (NN_author_year.pdf)", "DONE" if not nopdf else ("OPEN" if len(nopdf) == 9 else "PARTIAL"), f"missing: {nopdf} (paywalled ones go on the library list)")
add(W, ".bib file available", "DONE" if rglob("*.bib") else "OPEN", "" if rglob("*.bib") else "get it from the shared Drive")
add(W, "D5 front matter dates and signatures", "MANUAL", "needs the supervisor's answers (via Vaibhav's Week 1 note)")

# ---------------------------------------------------------------- week 3
W = "Week 3"
for f in ("tests/test_security_checks.py", "tests/test_byte_adapter.py", "notes/ch4_4_draft.md", "scratch/overhead_table.py", "experiments/e8_roundtrip.py", "experiments/e3_ablation.py", "experiments/summarize_results.py", "experiments/build_results_sheet.py"):
    need(W, f, f)
ra = text("notes/randomness_audit.md")
mk = len(re.findall(r"CONFIRM|CHECK|Confirm|Ask ", ra))
add(W, "D3 randomness audit table", "OPEN" if not ra else ("PARTIAL" if mk else "DONE"), f"{mk} row(s) still say CONFIRM / CHECK / Ask" if ra else "missing")
cl = text("notes/implementation_security_checklist.md")
un, ck = len(re.findall(r"- \[ \]", cl)), len(re.findall(r"- \[[xX]\]", cl))
add(W, "D3 security checklist ticked", "OPEN" if not cl else ("DONE" if not un and ck else "PARTIAL"), f"{ck} ticked, {un} not ticked" if cl else "missing")
add(W, "D3 6.12c and rewritten old 6.10.3", "MANUAL", "writing in the report; no file to check")
todo = text("experiments/adapter.py").count("raise NotImplementedError")
wavs = [p for p in rglob("*.wav") if "carriers" in p.parts]
add(W, "experiments adapter filled in", "DONE" if exists("experiments/adapter.py") and todo == 0 else "BLOCKED", f"{todo} function(s) still NotImplementedError", "Tarun / Vaibhav / Yatharth (layer function names)")
add(W, "6 real clips in audio/carriers", "DONE" if len(wavs) >= 6 else "BLOCKED", f"found {len(wavs)}", "Yatharth")
e8 = rows("results/e8_roundtrip.csv")
if not e8:
    add(W, "D1 E8 end-to-end results", "BLOCKED" if todo else "OPEN", "no results yet; needs the facade" if todo else "run: python experiments\\e8_roundtrip.py", "Tarun / Vaibhav" if todo else "")
else:
    bad = sum(1 for x in e8 if x.get("roundtrip_identical") != "True" or "WRONG_BYTES" in (x.get("wrong_key", "") + x.get("damaged_wav", "") + x.get("no_qkd_key_file", "")))
    syn = any(x.get("clip", "").startswith("test_clip") for x in e8)
    add(W, "D1 E8 end-to-end results", "PARTIAL" if bad or syn else "DONE", f"{len(e8)} cases, {bad} problem case(s)" + ("; SYNTHETIC clips: smoke test only" if syn else ""))
e3 = rows("results/e3_ablation.csv")
if not e3:
    add(W, "D2 E3 ablation results", "BLOCKED" if (len(wavs) < 6 or todo) else "OPEN", "needs the 6 clips, the audio layer, the final step/frame size and a no-permutation switch" if (len(wavs) < 6 or todo) else "run: python experiments\\e3_ablation.py", "Yatharth" if (len(wavs) < 6 or todo) else "")
else:
    syn = any(x.get("clip", "").startswith("test_clip") for x in e3)
    add(W, "D2 E3 ablation results", "PARTIAL" if syn else "DONE", f"{len(e3)} rows" + ("; SYNTHETIC clips: smoke test only" if syn else ""))
ci = rows("results/clip_info.csv")
filled = sum(1 for x in ci if x.get("source", "").strip() and x.get("licence", "").strip())
if not ci:
    add(W, "D4 clip table (4.8)", "BLOCKED", "no results/clip_info.csv; needs the real clips and the info sheet", "Yatharth")
else:
    add(W, "D4 clip table (4.8)", "DONE" if filled == len(ci) and len(ci) >= 6 else "PARTIAL", f"{len(ci)} clips, {filled} with source and licence filled")
cr = rows("notes/my_claims_rows.csv")
op = sum(1 for x in cr if x.get("status", "").strip().lower() == "open")
add(W, "D5 claims-register rows", "OPEN" if not cr else ("DONE" if not op else "PARTIAL"), f"{op} of {len(cr)} still open (need workbook cells)" if cr else "missing")
add(W, "D5 your results workbook", "DONE" if exists("results/uday_results.xlsx") else "OPEN", "build after E3/E8 data: python experiments\\build_results_sheet.py")
fr = rglob("final_results*")
add(W, "D5 merged final_results.xlsx", "DONE" if fr else "BLOCKED", "", "Tarun")
add(W, "D5 Week 3 note sent to supervisor", "MANUAL", "template is in the Week 3 message; confirm you sent it")
add(W, "[20] result sent to Vaibhav", "MANUAL", "read Kyber spec Section 1.4, compare with Table 4.1, then reply")
add(W, "capacity decision (51,660 B or 51,652 B)", "MANUAL", "team decision; update Table 4.2 and the 6.12d percentage when it is made", "team")
add(W, "your pull request reviewed by Yatharth", "MANUAL", "check the PR page on GitHub")

# ---------------------------------------------------------------- week 4 prep
W = "Week 4 prep"
need(W, "container layout figure", "report/figures/container_layout.png")
need(W, "Tables 3.1 / 3.2 draft", "report/tables/tables_3_1_3_2_draft.md")
need(W, "AES/HMAC snippet extracted", "report/snippets/aes_hmac_snippet.py")
ab = text("report/abstract_draft.txt")
slots = len(re.findall(r"\[[A-Z0-9_]+\]", ab))
add(W, "abstract numbers filled", "OPEN" if not ab else ("DONE" if not slots else "BLOCKED"), f"{slots} unfilled slot(s) need final_results.xlsx" if ab else "missing", "Tarun (workbook)")
need(W, "symbols and abbreviations draft", "report/symbols_abbreviations_draft.md")
need(W, "comment-response log (for Wed)", "report/comment_response_uday.csv")

# ---------------------------------------------------------------- print
cur = None
for week, task, status, detail, who in items:
    if week != cur:
        print(f"\n== {week}")
        cur = week
    line = f"  {status:8s} {task}"
    if detail:
        line += f"  - {detail}"
    if who and status == "BLOCKED":
        line += f"  [waiting on: {who}]"
    print(line)

order = ["DONE", "OPEN", "PARTIAL", "BLOCKED", "MANUAL"]
print("\n== summary:", ", ".join(f"{s} {sum(1 for i in items if i[2] == s)}" for s in order))
print("\n== YOUR HANDS (OPEN / PARTIAL)")
for week, task, status, detail, who in items:
    if status in ("OPEN", "PARTIAL"):
        print(f"  [{week}] {task}" + (f"  - {detail}" if detail else ""))
print("\n== WAITING ON OTHERS")
by = defaultdict(list)
for week, task, status, detail, who in items:
    if status == "BLOCKED":
        by[who or "?"].append(task)
for who, tasks in by.items():
    print(f"  {who}:")
    for t in tasks:
        print(f"     - {t}")
print("\n== CONFIRM YOURSELF (MANUAL)")
for week, task, status, detail, who in items:
    if status == "MANUAL":
        print(f"  [{week}] {task}" + (f"  - {detail}" if detail else ""))
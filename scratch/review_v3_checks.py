"""review_v3_checks.py - evidence for the F-01..F-18 and G-01..G-03 review. It gathers; YOU set the status."""
import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
EXCL = [":(exclude)tests/*", ":(exclude)scratch/*", ":(exclude)archive/*", ":(exclude)venv/*"]
LS = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()


def grep(pattern, *paths, exclude=True):
    cmd = ["git", "grep", "-n", "-I", "-i", "-E", pattern, "--"] + (list(paths) or ["*.py"]) + (EXCL if exclude else [])
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).stdout
    return [l[:140] for l in out.splitlines() if l.strip()]


def files(pattern):
    return [f for f in LS if re.search(pattern, f, flags=re.I)]


def text(p):
    try:
        return (ROOT / p).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def short(lines, n=5):
    return lines[:n] + ([f"... {len(lines) - n} more"] if len(lines) > n else []) or ["(nothing found)"]


def csv_blanks(p):
    t = text(p)
    if not t.strip():
        return [f"{p}: missing or empty"]
    rows = list(csv.DictReader(t.splitlines()))
    out = [f"{p}: {len(rows)} rows"]
    for col in (rows[0].keys() if rows else []):
        if re.search(r"licen|source", col or "", flags=re.I):
            out.append(f"  column '{col}': {sum(1 for r in rows if not (r.get(col) or '').strip())} blank")
    return out


def claims_open():
    total = open_ = 0
    for f in files(r"claims.*\.csv$|claims_rows.*\.csv$"):
        for r in csv.DictReader(text(f).splitlines()):
            st = (r.get("status") or r.get("Status") or "").strip().lower()
            if st:
                total += 1
                open_ += st in ("open", "todo", "tbd", "pending")
    return [f"claims rows with a status: {total}; still open: {open_}"]


pytest_cfg = [f"{f}: " + ("testpaths = tests" if re.search(r"testpaths\s*=\s*tests", text(f)) else "no testpaths line")
              for f in ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini") if (ROOT / f).exists()]
lock = [l for l in text("requirements.txt").splitlines() if "reedsolo" in l.lower()]

ITEMS = [
    ("F-01", "Hidden data detectable", "AUC table (<= 0.60 pass mark), payload limit in code, limit stated in the report",
     [f"files: {', '.join(files(r'auc|steganalysis|e9')[:6]) or 'none found'}"] + short(grep(r"fraction|payload_cap|MAX_PAYLOAD", "code/audio_layer/*.py"), 3)),
    ("F-02", "Bad WAV stops the program", "T25; no direct WAV read outside the safe loader",
     short([l for l in grep(r"wavfile\.read|wave\.open|soundfile|librosa\.load") if "audio_io" not in l]) + [f"loader: {', '.join(files(r'audio_io')) or 'NOT FOUND'}"]),
    ("F-03", "v1 default", "T31; run the CLI with no extra flags and read the container version it wrote",
     short(grep(r"--container|default\s*=\s*['\"]?v?[123]", "code/*.py"))),
    ("F-04", "Receiver key not verified", "T22; hide refuses an unsigned or unpinned receiver key",
     short(grep(r"pinned|fingerprint|verify_receiver", "code/key_layer/*.py", "code/facade*.py"))),
    ("F-05", "Weak passphrase", "T23; 12 characters; scrypt N = 2^17",
     short(grep(r"MIN_PASSPHRASE|log_?n\b|scrypt|131072|2 ?\*\* ?17", "code/key_layer/*.py"))),
    ("F-06", "GUI uses mock code", "T32; no mock imports in the GUI",
     short(grep(r"facade_mock|mock", "code/gui*.py", "code/*gui*.py"))),
    ("F-07", "Fragile message", "T27; sync marker and ECC in the tool; MP3 stays a limit",
     [f"tests: {', '.join(files(r'tests/.*(ecc|sync|channel)')[:5]) or 'none'}"]),
    ("F-08", "Replay", "T28 to T30; the facade writes a temp file, commits, then renames",
     [f"tests: {', '.join(files(r'tests/test_t2[89]|tests/test_t30'))}"] + short(grep(r"ReplayGuard|\.commit\(", "code/*.py"), 4)),
    ("F-09", "Only mono 16-bit WAV", "T25; clear message and guide",
     short(grep(r"AudioFormatError", "code/*.py", "code/audio_layer/*.py"), 4)),
    ("F-10", "No licence or source", "sources.csv has no blank licence; LICENSE file exists",
     [f"LICENSE: {', '.join(files(r'^licen[sc]e')) or 'NOT FOUND'}"] + csv_blanks("audio/carriers/sources.csv")),
    ("F-11", "Header position from the public key", "T26; the stego key is used for the positions (and the mask, R-7)",
     short(grep(r"stego_key|stego-key|stegokey", "code/*.py", "code/audio_layer/*.py", "code/key_layer/*.py"))),
    ("F-12", "Dashboard weaknesses", "scratch/dashboard_scan.py is clean; tests/test_dashboard_safety.py passes",
     short(grep(r"0\.0\.0\.0|debug\s*=\s*True|mkdtemp|maxUploadSize|MAX_CONTENT_LENGTH", "dashboard/*.py", exclude=False))),
    ("F-13", "Silent back-end fallback", "T24; liboqs by default; fallback only when asked",
     short(grep(r"pure.python|fallback", "code/key_layer/selector.py"))),
    ("F-14", "Combiner, memory, overwrite", "(a) ciphertexts and public keys are hashed; (b) limit stated; (c) overwrite warning",
     short(grep(r"def combine|hkdf|already exists|overwrite|--force", "code/key_layer/*.py", "code/*.py"), 6)),
    ("F-15", "Untidy repository", "one README; old and scratch files in an archive folder",
     [f"README files: {', '.join(files(r'(^|/)readme')) or 'none'}", f"archive folder: {'yes' if files(r'^archive/') else 'NOT FOUND'}"]),
    ("F-16", "pytest from the root", "python -m pytest -q from the root gives the same count as pytest tests -q", pytest_cfg or ["no pytest config found"]),
    ("F-17", "reedsolo in the lock file", "requirements.txt contains reedsolo==1.7.0", lock or ["reedsolo NOT in requirements.txt"]),
    ("F-18", "CLI traps", "--container accepted anywhere; the ECC error text mentions --ecc; demo script",
     short(grep(r"--ecc|--container", "code/tool_cli_v2.py"), 5)),
    ("G-01", "Report still describes v1", "the stale-terms scan of the final DOCX is clean", ["run scratch/stale_v2_terms.py and scratch/placeholder_scan.py on the report"]),
    ("G-02", "E2 uses container v1", "the E2 sheet names container v2 and the rerun date", short(grep(r"container.?v2|container_v2", "tools/*.py", "results/*", exclude=False), 3)),
    ("G-03", "Claims open, .exe, tag", ".exe built; tag v3-security-final; no open claims row", claims_open() + [f"build script: {', '.join(files(r'build_exe')) or 'none'}"]),
]
out = ["# Security review v3 (reviewer: Uday). Status: fixed / reduced (give the number) / accepted limit (give the reason).", "",
       "| ID | Loophole | How to verify | Evidence found by the script | Status | Notes and owner |", "|---|---|---|---|---|---|"]
for item, name, how, ev in ITEMS:
    out.append(f"| {item} | {name} | {how} | " + "<br>".join(e.replace("|", "/") for e in ev) + " | | |")
dest = ROOT / "notes" / "week6" / "security_review_v3_EVIDENCE.md"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text("\n".join(out) + "\n", encoding="utf-8")
print("written", dest)
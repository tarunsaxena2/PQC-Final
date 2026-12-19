"""Week 5 readiness table: what is done, what is still open, before the tag.

Usage:  python scripts\\readiness_v2.py            (print table)
        python scripts\\readiness_v2.py --strict   (exit 1 if a BLOCKING item is open)

Checks only files and git state. Human steps (sign-off, sir's approval) are read from
docs/week5/d1_signoff.md: a line with "[x]" counts as done, "[ ]" as open.
"""
from __future__ import annotations
import hashlib, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs/week5/facade_v2_spec.md"
SIGN = ROOT / "docs/week5/d1_signoff.md"


def git(*a: str) -> str:
    try:
        r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    except OSError:
        return ""


def checked(label: str, text: str) -> bool | None:
    """True/False if a line containing `label` has [x]/[ ]; None if the line is missing."""
    for line in text.splitlines():
        if label.lower() in line.lower():
            m = re.search(r"\[( |x|X)\]", line)
            if m:
                return m.group(1).lower() == "x"
    return None


def spec_sha() -> str:
    return hashlib.sha256(SPEC.read_bytes()).hexdigest()[:12] if SPEC.exists() else "-"


def rows() -> list[tuple[str, str, bool, str]]:
    """(item, owner, done, blocking?) -> returned as (item, owner, done, note)."""
    out: list[tuple[str, str, bool, str]] = []
    sign = SIGN.read_text(encoding="utf-8") if SIGN.exists() else ""

    def add(item: str, owner: str, ok: bool, note: str = "") -> None:
        out.append((item, owner, ok, note))

    add("D1 spec file present", "Tarun", SPEC.exists(), f"sha256 {spec_sha()}")
    for who in ("Vaibhav", "Yatharth", "Uday", "Tarun"):
        v = checked(f"sign-off {who}", sign)
        add(f"D1 sign-off: {who}", who, bool(v), "tick [x] in docs/week5/d1_signoff.md")
    v = checked("sir approval", sign)
    add("Sir's approval", "Tarun", bool(v), "tick [x] after sir says yes")
    add("D2 facade_cv2 + CLI v2 code", "Tarun",
        (ROOT / "code/facade_cv2.py").exists() and (ROOT / "code/tool_cli_v2.py").exists())
    hs = any("def header_seed" in f.read_text(encoding="utf-8", errors="ignore")
             for f in (ROOT / "code" / "audio_layer").rglob("*.py")) if (ROOT / "code" / "audio_layer").exists() else False
    add("D2 audio header_seed(ek) delivered (Yatharth)", "Yatharth", hs,
        "needs code/audio_layer/audio_v2.py")
    raw = list((ROOT / "results/v2/raw").glob("*")) if (ROOT / "results/v2/raw").exists() else []
    add("D3 raw timing runs kept (results/v2/raw)", "Tarun", len(raw) >= 3,
        f"{len(raw)} files; need >= 3 repeats")
    add("D3 e8 median csv", "Tarun", (ROOT / "results/v2/e8_median.csv").exists())
    add("D4 final_results_v2.xlsx", "Tarun", (ROOT / "results/v2/final_results_v2.xlsx").exists(),
        "python tools\\make_workbook_v2.py")
    add("D4 claims_register_v2.csv", "Tarun", (ROOT / "report/claims/claims_register_v2.csv").exists(),
        "python scripts\\claims_v2.py")
    add("D5 README v2 + limitations_v2", "Tarun",
        (ROOT / "docs/week5/limitations_v2.md").exists() and "Week 5" in (ROOT / "README.md").read_text(encoding="utf-8", errors="ignore"))
    add("D5 exe built (dist\\pqc_stego_v2*.exe)", "Tarun",
        any((ROOT / "dist").glob("*.exe")) if (ROOT / "dist").exists() else False,
        "tools\\build_exe_v2.bat")
    t15 = [f for f in list((ROOT / "results").rglob("*t15*")) + list((ROOT / "notes").rglob("*t15*"))
           if "v2" in f.name.lower() or "v2" in str(f.parent).lower()]
    add("D5 T15 clean-install log (Vaibhav)", "Vaibhav", bool(t15), "needs a v2 log (name or folder contains v2), not the old Week 4 one")
    add("Final tag v2-hardening-final", "Tarun", "v2-hardening-final" in git("tag", "--list").split())
    return out


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    table = rows()
    w = max(len(r[0]) for r in table)
    print(f"Branch: {git('rev-parse', '--abbrev-ref', 'HEAD') or '?'}   spec sha256 {spec_sha()}\n")
    for item, owner, ok, note in table:
        print(f"{'DONE' if ok else 'OPEN':4}  {item:<{w}}  {owner:<8} {note if not ok else ''}")
    pre = [r for r in table if r[0] != "Final tag v2-hardening-final"]
    open_ = [r for r in pre if not r[2]]
    print(f"\n{len(pre) - len(open_)} of {len(pre)} done, {len(open_)} open before the tag")
    print("Reminder: never move tag audio-layer-final or the v7 submission.")
    return 1 if (strict and open_) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

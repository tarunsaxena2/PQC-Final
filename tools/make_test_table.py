r"""Test summary table T1 to T16 for Section 6.1, built from a real pytest run.

    python tools\make_test_table.py                 # runs pytest (about 1 minute), then writes the table
    python tools\make_test_table.py --junit results\vaibhav\pytest_junit.xml --no-run
Writes report\tables\vaibhav_test_summary.md. A test ID with no automated test says so; T15 is the manual clean-install test.
"""
import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUNIT = ROOT / "results" / "vaibhav" / "pytest_junit.xml"
# (ID, what it checks, layer / back-end, test file stem)
TESTS = [
    ("T1", "Key agreement at ML-KEM-512 / 768 / 1024", "key layer: liboqs, OpenSSL, pure-Python", "test_t1_key_agreement"),
    ("T2", "Cross-back-end agreement, FIPS 203 sizes, same public key from the same seed, cross-decapsulation", "key layer", "test_t2_cross_backend"),
    ("T3", "Implicit rejection: corrupted ciphertext gives a different secret, no exception", "key layer", "test_t3_implicit_rejection"),
    ("T4", "HKDF determinism, key separation, 64 B output, hybrid input", "key layer", "test_t4_hkdf"),
    ("T5", "AES-CBC round trip: 0, 1, 15, 16, 17 B and 1 MiB", "container", "test_t5_aes_roundtrip"),
    ("T6", "Tamper detection: one flipped bit is rejected", "container", "test_t6_tamper"),
    ("T7, T8", "Permutation valid, key-dependent, deterministic; QIM embed / extract round trip", "audio layer", "test_audio_core"),
    ("T9", "16-bit WAV save and read back: BER = 0, dither on and off", "audio layer", "test_t9_wav"),
    ("T10", "'Payload too large' error with no partial output", "audio layer", "test_t10_too_large"),
    ("T11", "Wrong key / wrong passphrase fails cleanly; missing QKD key file fails cleanly", "container + facade", "test_t11_wrong_key|test_facade_real"),
    ("T12", "GUI smoke test (keygen, hide, extract, benchmark tab)", "tool layer", "test_gui_smoke"),
    ("T13", "--selftest and --cli --quick exit 0", "tool layer", "test_t13_selftest"),
    ("T14", "Header round trip (magic, version, level, mode byte, ciphertext, length)", "container", "test_t14_header"),
    ("T15", "Clean install on a fresh Windows account with pinned requirements", "manual: tools\\clean_install_test.bat", None),
    ("T16", "BB84-sim: agreement, QBER rise with an eavesdropper, sifting, sampling, reconciliation, tag, privacy amplification, retries", "key layer", "test_t16_bb84"),
]


def parse(junit):
    res = {}
    for tc in ET.parse(junit).getroot().iter("testcase"):
        stem = tc.get("classname", "").split(".")[-1] if tc.get("classname") else ""
        status = "failed" if tc.find("failure") is not None or tc.find("error") is not None else \
            "skipped" if tc.find("skipped") is not None else "passed"
        skip = tc.find("skipped")
        if skip is not None and skip.get("type") == "pytest.xfail":
            status = "xfail"
        res.setdefault(stem, []).append(status)
    return res


def table(res):
    rows = []
    for tid, what, layer, stems in TESTS:
        if stems is None:
            rows.append([tid, what, layer, "-", "manual"])
            continue
        st = [s for stem in stems.split("|") for s in res.get(stem, [])]
        if not st:
            rows.append([tid, what, layer, "0", "NO AUTOMATED TEST"])
            continue
        passed, failed = st.count("passed"), st.count("failed")
        extra = f" ({st.count('skipped')} skipped)" if st.count("skipped") else ""
        extra += f" ({st.count('xfail')} expected-fail)" if st.count("xfail") else ""
        rows.append([tid, what, layer, f"{passed} of {len(st)}{extra}", "FAIL" if failed else "PASS"])
    total = sum(len(v) for v in res.values())
    head = "| ID | What it checks | Layer / back-end | Tests passed | Result |\n|---|---|---|---|---|\n"
    body = "\n".join("| " + " | ".join(r) + " |" for r in rows)
    return f"# Test summary (T1 to T16)\n\n{head}{body}\n\nTotal automated tests in this run: {total}.\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", default=str(JUNIT))
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    if not a.no_run:
        Path(a.junit).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", f"--junitxml={a.junit}"], cwd=ROOT)
    if not Path(a.junit).is_file():
        sys.exit(f"{a.junit} not found.")
    out = ROOT / "report" / "tables" / "vaibhav_test_summary.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = table(parse(a.junit))
    out.write_text(text, encoding="utf-8")
    print(text)
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()

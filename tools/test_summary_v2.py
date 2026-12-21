"""Test summary table (T1 to T21) for section 6.1, built from a real pytest run. Owner: Vaibhav Gautam.

    python tools/test_summary_v2.py                 # runs pytest (about 2 minutes), then writes the table and section 6.1
    python tools/test_summary_v2.py --junit results\\vaibhav\\v2\\pytest_junit.xml    # reuse a finished run

Run it on the project machine AFTER the code freeze: every number in 6.1 must come from the final run.
Writes: report/tables/vaibhav_test_summary_v2.md and report/sections/6_1_test_summary.md.
"""
import argparse
import platform
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUNIT = ROOT / "results" / "vaibhav" / "v2" / "pytest_junit.xml"

# (id, what it checks, layer, [test files])
GROUPS = [
    ("T1", "Key agreement at ML-KEM-512 / 768 / 1024", "key layer: liboqs, OpenSSL, pure-Python", ["test_t1_key_agreement"]),
    ("T2", "Cross-back-end agreement, FIPS 203 sizes, same public key from the same seed, cross-decapsulation", "key layer", ["test_t2_cross_backend"]),
    ("T3", "Implicit rejection: a corrupted ciphertext gives a different secret, no exception", "key layer", ["test_t3_implicit_rejection"]),
    ("T4", "HKDF determinism, key separation, 64 B output, hybrid input", "key layer", ["test_t4_hkdf"]),
    ("T5", "AES round trip: 0, 1, 15, 16, 17 B and 1 MiB", "container", ["test_t5_aes_roundtrip"]),
    ("T6", "Tamper detection: one flipped bit is rejected", "container", ["test_t6_tamper", "test_t6_x25519"]),
    ("T7, T8", "Permutation valid, key-dependent, deterministic; QIM embed / extract round trip", "audio layer", ["test_audio_core", "test_audio_stub", "test_byte_adapter"]),
    ("T9", "16-bit WAV save and read back: BER = 0", "audio layer", ["test_t9_wav"]),
    ("T10", "Payload too large: clear error, no partial output", "audio layer", ["test_t10_too_large"]),
    ("T11", "Wrong key / wrong passphrase / missing QKD key file fails cleanly", "container + facade", ["test_t11_wrong_key"]),
    ("T12", "GUI smoke test (keygen, hide, extract, benchmark tab)", "tool layer", ["test_gui_smoke", "test_gui_screenshots"]),
    ("T13", "--selftest and --cli --quick exit 0", "tool layer", ["test_t13_selftest"]),
    ("T14", "Header round trip (v1: magic, version, level, mode byte, ciphertext, length)", "container", ["test_t14_header"]),
    ("T15", "Clean install on a fresh Windows account (manual)", "manual: tools\\clean_install_test.bat", []),
    ("T16", "BB84-sim: agreement, QBER rise with an eavesdropper, sifting, sampling, reconciliation, tag, privacy amplification, retries", "key layer", ["test_t16_bb84"]),
    ("T17 to T19", "Container v2: round trip, tamper rejection, header-parser fuzzing", "container v2", ["test_t17_container_v2_roundtrip", "test_t18_container_v2_tamper", "test_t19_container_v2_fuzz", "test_v2_glue_contract", "test_v2_review_checks"]),
    ("T20, T21 (audio v2)", "Header position, low-payload policy, input validation", "audio layer v2", ["test_audio_v2"]),
    ("V8", "Key schedule v2, per-mode keys, ML-DSA sender authentication and pinning, key and nonce reuse, size model", "key layer v2",
     ["test_v8_keys_v2", "test_v8_sender_auth", "test_v8_handoff_api", "test_v8_key_reuse", "test_v8_sizes", "test_signing", "test_dk_storage", "test_keygen_tool", "test_hybrid_files", "test_hybrid_x25519", "test_key_container_integration", "test_key_layer_interface", "test_pure_backend", "test_selector", "test_zeroise"]),
    ("Tool", "Facade, CLI and GUI layers (v1 and v2), dashboard", "tool layer",
     ["test_facade_real", "test_tool_layer", "test_tool_cli_real", "test_tool_cli_v2", "test_tool_cli_cv2", "test_stego_dashboard", "test_dashboard_compare", "test_dashboard_pages"]),
    ("Bench", "Benchmark harness, report tables, workbook, noise check, security checks", "tool layer",
     ["test_e2_pipeline", "test_make_report_tables", "test_merge_results", "test_workbook_v2", "test_check_noise", "test_security_checks", "test_final_tools", "test_week3_final_tools", "test_week3_runners", "test_readiness_v2"]),
]


def run_pytest():
    JUNIT.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", "tests", "-q", f"--junitxml={JUNIT}"]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT)


def collect(path):
    per = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        cn = tc.get("classname", "")
        if not cn:                                   # a module-level skip has no class name: the module is in the name
            mod = tc.get("name", "").split(".")[-1]
        else:
            mod = cn.split(".")[1] if "." in cn else cn
        mod = re.sub(r"^tests?\.", "", mod)
        status = "passed"
        if tc.find("failure") is not None or tc.find("error") is not None:
            status = "failed"
        elif tc.find("skipped") is not None:
            status = "skipped"
        per.setdefault(mod, {"passed": 0, "skipped": 0, "failed": 0})[status] += 1
    return per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", default=None)
    ap.add_argument("--draft", action="store_true", help="put a DRAFT banner on the section (not the final run)")
    a = ap.parse_args()
    path = Path(a.junit) if a.junit else JUNIT
    if not a.junit:
        run_pytest()
    per = collect(path)
    known = {m for g in GROUPS for m in g[3]}
    other = {m: c for m, c in per.items() if m not in known}
    rows, tot = [], {"passed": 0, "skipped": 0, "failed": 0}
    for gid, what, layer, files in GROUPS:
        c = {"passed": 0, "skipped": 0, "failed": 0}
        for f in files:
            for k, v in per.get(f, {}).items():
                c[k] += v
        n = sum(c.values())
        for k in tot:
            tot[k] += c[k]
        if not files:
            rows.append(f"| {gid} | {what} | {layer} | - | manual (log in results/vaibhav/) |")
        elif n == 0:
            rows.append(f"| {gid} | {what} | {layer} | 0 | NO TESTS FOUND |")
        else:
            res = "PASS" if c["failed"] == 0 else "FAIL"
            txt = f"{c['passed']} of {n}" + (f" ({c['skipped']} skipped)" if c["skipped"] else "")
            rows.append(f"| {gid} | {what} | {layer} | {txt} | {res} |")
    for m, c in other.items():
        for k in tot:
            tot[k] += c[k]
    total = sum(tot.values())
    table = ["| ID | What it checks | Layer / back-end | Tests passed | Result |", "|---|---|---|---|---|", *rows]
    py = platform.python_version()
    try:
        import oqs
        lib = oqs.oqs_version()
    except (Exception, SystemExit):
        lib = "not available"
    note = (f"Total automated tests in this run: {total} ({tot['passed']} passed, {tot['skipped']} skipped, {tot['failed']} failed). "
            f"Environment: {platform.platform()}, Python {py}, liboqs {lib}. "
            + (f"{sum(sum(c.values()) for c in other.values())} further tests are in files not listed above. " if other else ""))
    TAB = ROOT / "report" / "tables" / "vaibhav_test_summary_v2.md"
    TAB.parent.mkdir(parents=True, exist_ok=True)
    TAB.write_text("# Test summary (T1 to T21, v2)\n\n" + "\n".join(table) + "\n\n" + note + "\n", encoding="utf-8")
    banner = ("> **DRAFT numbers: this table was generated on a development machine. Regenerate on the project machine after the code freeze "
              "(`python tools\\test_summary_v2.py`) and delete this line.**\n\n" if a.draft else "")
    sec = ["# 6.1 Test summary", "", banner +
           "Correctness tests ran before any benchmark and all of them are run with pytest on Windows. Table 6.1 lists them by the identifiers of the test plan. "
           "The key-layer rows (T1 to T4, T16) were run against liboqs; the pure-Python and OpenSSL back-ends are compared with liboqs in T1 and T2. "
           "Rows T17 to T19 cover container v2 (round trip, tamper rejection, header-parser fuzzing); the V8 row covers the Week 5 key layer "
           "(key schedule v2, per-mode keys, ML-DSA sender authentication with key pinning, key and nonce reuse).", "",
           "**Table 6.1: Test summary**", "", *table, "", note, "",
           f"Skipped tests are not failures: they are tests that do not apply on the machine or to a parameter set (for example the X25519 hybrid exists for ML-KEM-768 only, "
           f"and the GUI smoke test needs a display). T15 is a manual test: a clean install on a fresh Windows account, run by a different team member than the author of the README; its log is `results/vaibhav/t15_v2_log.txt`.", ""]
    SEC = ROOT / "report" / "sections" / "6_1_test_summary.md"
    SEC.write_text("\n".join(sec), encoding="utf-8")
    print(note)
    print(f"Saved {TAB}\nSaved {SEC}")
    if tot["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()

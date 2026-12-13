r"""
add_issues.py - append the Week 1 Day 3 findings to results\issue_log.csv.

Usage (cmd, from the repo root):  python docs\week1_week2\tools\add_issues.py
Uses today's date from the machine clock and continues the ID numbering.
Safe to run twice: it skips a row whose description is already in the log.
"""
import csv
import datetime
from pathlib import Path

LOG = Path("results") / "issue_log.csv"

NEW = [
    ("audio", "Quick-run console prints capacity 20640 B but the Excel Summary sheet stores capacity_bytes as capacity minus 8 B (20632). Use one capacity figure everywhere", "medium", "Yatharth"),
    ("key", "BB84 classical bytes at 2048 qubits are about 946-947 B in the quick run, the old report says about 739 B. The code sums bytes over retry sessions. Define B_QKD (Eq. 6.2) and use the final-run figure only", "medium", "Vaibhav"),
    ("tool", "Pipeline sheet has t_kx_ms and t_total_ms but no latency share column. Add rho = t_kx_ms / t_total_ms (V7-5)", "medium", "Tarun"),
    ("tool", "Pipeline sheet has wire_bytes and payload_bytes but no wire percent of payload column (T2)", "low", "Tarun"),
    ("tool", "GUI and CLI defaults are 10 KEM trials and 5 pipeline trials. Plan needs 30 plus KEM trials (pure-Python 10 plus) and 10 plus pipeline runs for memory", "medium", "Tarun"),
    ("tool", "Summary sheet records python, platform, cpu, numpy, liboqs, openssl_mlkem but not cryptography, scipy and psutil versions (V7-9)", "low", "Tarun"),
]


def main():
    rows = list(csv.reader(LOG.open(encoding="utf-8", newline="")))
    existing = " ".join(r[4] for r in rows[1:] if len(r) > 4)
    last = max((int(r[0]) for r in rows[1:] if r and r[0].isdigit()), default=0)
    today = datetime.date.today().isoformat()
    added = 0
    with LOG.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        for module, desc, sev, owner in NEW:
            if desc in existing:
                continue
            last += 1
            w.writerow([last, today, "Tarun", module, desc, sev, owner, "open"])
            added += 1
    print("Added %d issue(s). Last ID: %d" % (added, last))


if __name__ == "__main__":
    main()
